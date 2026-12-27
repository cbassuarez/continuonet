"""Fixed R023 phrase study. Run from the repository root. Uses only local table archives."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from math import log
from pathlib import Path
from statistics import mean
import sys
from zipfile import ZipFile
import numpy as np
import phrases23 as model

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SPECIAL = ROOT/'pretrain/specials'
LOCAL = ROOT/'local'
sys.path.insert(0,str(SPECIAL))
import fifths
from cadence_source_tonal import table, keyboard, align, Skip
from left.extract import dcml_split


def transfer(family, source, counts):
    folder = 'pretrain/round-009/sources' if family=='cpe_bach_keyboard' else 'specials/left'
    path = LOCAL/folder/source['file']
    assert sha256(path.read_bytes()).hexdigest()==source['sha256']
    with ZipFile(path) as z:
        root = z.namelist()[0]
        for f in sorted(z.namelist()):
            if not f.startswith(root+'harmonies/') or not f.endswith('.harmonies.tsv'):
                continue
            name = Path(f).name.removesuffix('.harmonies.tsv')
            file = 'notes/'+name+'.notes.tsv'
            labels = list(table(z.read(f)))
            if not any(r.get('cadence') for r in labels):
                counts['unmarked_scores'] += 1
                continue
            group = dcml_split(family,name)[0]
            info = dict(work=family+'/'+group,corpus=family,source=file,labelled_score=True)
            try:
                bass,uncertain = keyboard(z.read(root+file))
                rows = list(align(info,bass,labels,Counter(),[],uncertain))
            except (AssertionError, ValueError, KeyError, Skip) as exc:
                counts[type(exc).__name__] += 1
                continue
            counts['processed_scores'] += 1
            yield from rows


def sources(report):
    checks = json.loads((SPECIAL/'fifth-checks.json').read_text())
    sets = defaultdict(list)
    def keep(r):
        return r['primary_fifth'] and not r['figbass'] and r['after']!='edge'
    report['sources'] = checks['sources'].copy()
    for name,hash_value in checks['sources'].items():
        path = LOCAL/'specials/cadence-data'/name
        assert sha256(path.read_bytes()).hexdigest()==hash_value
        with path.open() as f:
            for r in map(json.loads,f):
                if keep(r):
                    sets[checks['folds'][r['work']] if name=='tonal.jsonl' else 'op03'].append(r)
    editions = json.loads((LOCAL/'specials/divisions/editions.json').read_text())['sources']
    report['archives'] = {}
    for name in ('bach_en_fr_suites','wf_bach_sonatas','cpe_bach_keyboard'):
        source = editions[name]['source']
        report['sources'][name] = source['sha256']
        counts = report['archives'][name] = Counter()
        sets[name] = [r for r in transfer(name,source,counts) if keep(r)]
    seen = set()
    for split,rows in sets.items():
        works = {r['work'] for r in rows}
        assert not seen.intersection(works)
        seen |= works
    assert len(sets['train']) == 999
    return sets


def label(r):
    return r['cadence']=='HC'


def fit(rows):
    x = np.array([model.features(r) for r in rows],float)
    y = np.array([label(r) for r in rows],float)
    def ridge(x,y):
        w = np.zeros(x.shape[1])
        penalty = np.full_like(w,2.)
        penalty[0] = .05
        for _ in range(30):
            p = 1/(1+np.exp(-x@w))
            gradient = x.T@(p-y)+penalty*w
            h = (x.T*(p*(1-p)))@x + np.diag(penalty)
            step = np.linalg.solve(h,gradient)
            w -= step
            if abs(step).max()<1.e-8:
                return w.tolist()
        raise ArithmeticError('No convergence')
    return dict(prior=[log(y.mean()/(1-y.mean()))],
                clock=ridge(x[:,:model.CLOCK],y), short=ridge(x[:,:model.SHORT],y),
                context=ridge(x,y), shuffled=ridge(x,np.random.default_rng(23013).permutation(y)))


def score(rows, fits, s01=True):
    for r in rows:
        pred = {k:model.probability(r,w) for k,w in fits.items()}
        if s01:
            x = fifths.features(r['approach'],*r['dur'],r['beat'],r['meter'],r['prev_figbass']=='6')
            pred['s01'] = fifths.predict(x)['HC']
        loss = {k:-log(p if label(r) else 1-p) for k,p in pred.items()}
        yield dict(work=r['work'], quality=r['quality'], label=label(r), loss=loss,
                   semitone=r['approach']==-1, sixth=r['prev_figbass']=='6',
                   preveto=model.screen(r), p=pred['context'])


def summary(rows):
    if not rows:
        return dict(n=0,works=0)
    by_work = defaultdict(list)
    for r in rows:
        by_work[r['work']].append(r)
    keys = tuple(rows[0]['loss'])
    losses = {work:{k:mean(r['loss'][k] for r in sample) for k in keys}
              for work,sample in sorted(by_work.items())}
    return dict(n=len(rows),hc=sum(r['label'] for r in rows),works=len(by_work),
        minor=sum(r['quality']=='m' for r in rows),
        minor_hc=sum(r['quality']=='m' and r['label'] for r in rows),
        semitone=sum(r['semitone'] for r in rows),
        semitone_hc=sum(r['semitone'] and r['label'] for r in rows),
        work_nats={k:round(mean(d[k] for d in losses.values()),7) for k in keys},
        context_wins={k:sum(d['context']<d[k] for d in losses.values()) for k in keys if k!='context'},
        context_short_delta={work:round(d['context']-d['short'],7) for work,d in losses.items()})


def focus(rows):
    sample = [r for r in rows if r['semitone'] and r['sixth']]
    offers = [r for r in sample if not r['preveto'] and r['p']>=.5]
    hits = sum(r['label'] for r in offers)
    return dict(n=len(sample), works=len({r['work'] for r in sample}),
                hc=sum(r['label'] for r in sample),minor=sum(r['quality']=='m' for r in sample),
                offers=len(offers), offered_works=len({r['work'] for r in offers}),
                hits=hits, precision=round(hits/len(offers),5) if offers else None,
                abstain=len(sample)-len(offers),
                decisions=Counter(r['preveto'] or ('proposed' if r['p']>=.5 else 'below-half') for r in sample),
                work_counts={w:[len(s),sum(r['label'] for r in s),len(o),sum(r['label'] for r in o)]
                    for w in sorted({r['work'] for r in sample})
                    for s in [[r for r in sample if r['work']==w]]
                    for o in [[r for r in offers if r['work']==w]]})


def main():
    report = {}
    sets = sources(report)
    train = sets.pop('train')
    fits = fit(train)
    report['fits'] = fits
    cv = []
    for work in sorted({r['work'] for r in train}):
        local = fit([r for r in train if r['work']!=work])
        cv.extend(score([r for r in train if r['work']==work],local,s01=False))
    results = {'train_work_cv':cv,**{k:list(score(rs,fits)) for k,rs in sets.items()}}
    report['scores'] = scores = {}
    for k,rows in results.items():
        scores[k] = dict(summary(rows),focus=focus(rows))
        print(k,scores[k]['n'],scores[k].get('work_nats'),{a:b for a,b in focus(rows).items() if a!='work_counts'})
    outside = report['outside'] = focus([r for k in sets for r in results[k]])
    main = [scores[k]['work_nats'] for k in ['train_work_cv','op03']]
    deltas = [r['context']-r['short'] for r in main]
    tests = dict(clock_and_shuffle=all(r['context']<min(r['clock'],r['shuffled']) for r in main),
                 additional_context=min(deltas)<0 and max(deltas)<=.01,
                 support=outside['n']>=10 and outside['works']>=3,
                 precision=outside['offers']>=5 and outside['offered_works']>=2 and
                    3*outside['hits']>=2*outside['offers'])
    report['gate'] = gate = dict(enabled=all(tests.values()),groups={k:v['works'] for k,v in scores.items()},
                               **tests)
    print('Outside',outside,'gate',gate)
    runtime = HERE/'phrases23.py'
    body = runtime.read_text()
    head,tail = body.split('# BEGIN-FIT\n')[0],body.split('# END-FIT\n')[1]
    runtime.write_text(head+'# BEGIN-FIT\nWEIGHTS = '+repr(tuple(fits['context']))+'\nGATE = '+repr(gate)+'\n# END-FIT\n'+tail)
    (HERE/'checks.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')


if __name__=='__main__':
    main()
