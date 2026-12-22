"""Written diminution at editorial cadences. See PROTOCOL.md. No training."""
import sys
from bisect import bisect_right
from collections import Counter, defaultdict
from fractions import Fraction
from hashlib import sha256
import json
import re
from pathlib import Path
from statistics import mean
from zipfile import ZipFile

import numpy as np

HERE = Path(__file__).resolve().parent
SPECIALS = HERE.parents[1]
sys.path.insert(0, str(SPECIALS))
from cadence_sources import OLD, ROOT, PPQ, MORE, dcml, ticks, table, write
from cadence_source_tonal import keys, ADDITIONAL

DEST = ROOT/'local/specials/divisions/contrast'
FOLDS = SPECIALS/'fifth-checks.json'
KINDS = ('HC','tonic','localV')
FIELDS = ('density','busiest','multi','run','extent','steps','turns')
SEED = 71024


def position(r):
    if r.get('cadence') not in ('HC','PAC','IAC') or r['figbass'] or r['chord_type'] not in ('M','m'):
        return
    if not r['root'] or r['root'] != r['bass_note']:
        return
    g,l,gm,lm = keys(r)
    root = (l+7*int(r['root'])) % 12
    if r['cadence']=='HC':
        if g==l and root==(g+7)%12:
            return 'HC'
    elif g==l==root:
        return 'tonic'
    elif l==root==(g+7)%12:
        return 'localV'


def part_stats(ns,start,stop,after,lo,hi):
    # For a post-arrival quarter, sound to its end without requiring a new attack there.
    i = bisect_right(ns,start,key=lambda n:n.on)-1
    t = stop-int(after)
    j = bisect_right(ns,t,key=lambda n:n.on)-1
    if i<0 or ns[i].end<=start or ns[j].end<=t or ns[i].midi<lo or ns[j].midi<hi:
        return
    path = ns[i:j+1]
    count = longest = turns = 0
    steps = []
    for a,b in zip(path,path[1:]):
        if a.end != b.on:
            return
        move = b.midi-a.midi
        if abs(b.step-a.step)==1 and 1<=abs(move)<=2:
            count += 1
            longest = max(longest,count)
            turns += int(count>1 and steps[-1]*move<0)
            steps.append(move)
        else:
            count = 0
    return dict(attacks=sum(n.on<stop for n in path[1:]),run=longest,steps=len(steps),turns=turns,
                extent=max(n.midi for n in path)-min(n.midi for n in path),
                sounding=[(n.on-start)/PPQ for n in path],midi=[n.midi for n in path])


def window(parts,bass,index,n,after):
    b = bass[index]
    start = b.on if after else b.on-n*PPQ
    stop = start+n*PPQ
    low = bisect_right(bass,start,key=lambda note:note.on)-1
    if low<0 or bass[low].end<=start:
        return
    curves = {}
    for k,notes in parts.items():
        s = part_stats(notes,start,stop,after,bass[low].midi,b.midi)
        if s:
            curves[k] = s
    if not curves:
        return
    vals = list(curves.values())
    top = max(v['attacks'] for v in vals)
    return dict(curves=curves, density=mean(v['attacks'] for v in vals)/n,
                busiest=top/n, multi=int(top>=2),
                **{k:mean(v[k] for v in vals) for k in FIELDS[3:]})


def extract(src,log):
    folds = json.loads(FOLDS.read_text())['folds']
    peri = src=='peri'
    family = 'peri' if peri else 'corelli'
    archive,digest = ADDITIONAL['peri'] if peri else ('corelli', MORE['corelli'])
    path = OLD/('round-009' if peri else 'round-006')/'sources'/(archive+'.zip')
    assert sha256(path.read_bytes()).hexdigest()==digest
    log.update(sha256=digest,files={},counts=Counter())
    c = log['counts']
    with ZipFile(path) as z:
        root = z.namelist()[0]
        for file in sorted(z.namelist()):
            if not file.startswith(root+'harmonies/'+('peri_' if peri else src)) or not file.endswith('.harmonies.tsv'):
                continue
            name = file.split('/')[-1].split('.')[0]
            work = 'peri/Euridice' if peri else 'corelli/'+name[:7]
            fold = 'transfer' if src=='op03' else folds[work]
            notes = z.read(root+'notes/'+name+'.notes.tsv')
            labels = z.read(file)
            log['files'][name] = dict(work=work,fold=fold,notes=sha256(notes).hexdigest(),
                                       harmony=sha256(labels).hexdigest())
            bass,parts,_ = dcml(notes,family,c)
            loc = {n.on:i for i,n in enumerate(bass)}
            harm = list(table(labels))
            times = [ticks(r['quarterbeats_all_endings']) for r in harm]
            assert times == sorted(times)
            multiplicity = Counter(times)
            for j,r in enumerate(harm):
                kind = position(r)
                if not kind:
                    continue
                c[kind+'_labels'] += 1
                t = times[j]
                i = loc.get(t)
                g,l,_,_ = keys(r)
                if multiplicity[t]!=1 or not i or bass[i-1].end!=t or bass[i].midi%12 != (l+7*int(r['root']))%12:
                    c[kind+'_unaligned'] += 1
                    continue
                a,b = bass[i-1:i+1]
                row = dict(source=src,work=work,movement=name,fold=fold,kind=kind,mark=r['cadence'],
                           key=r['globalkey'],local=r['localkey'],chord=r['chord'],quality=r['chord_type'],
                           measure=r['mn'],beat=float(Fraction(r['mn_onset'])*4),arrival=t/PPQ,
                           bass=[a.midi,b.midi],duration=(t-a.on)/PPQ,landing=(b.end-t)/PPQ,
                           descending_mi=b.midi-a.midi==-1 and b.step-a.step==-1,
                           one=window(parts,bass,i,1,False),two=window(parts,bass,i,2,False),after=None)
                if b.end-t>=PPQ and (j+1==len(times) or times[j+1]-t>=PPQ) and float(r['duration_qb'] or 0)>=1:
                    row['after'] = window(parts,bass,i,1,True)
                for k in ('one','two','after'):
                    if not row[k]:
                        c[kind+'_missing_'+k] += 1
                yield row


def split(rows, key):
    groups = defaultdict(list)
    for r in rows:
        groups[r[key]].append(r)
    return groups


def stats(rows,k):
    return np.mean([[r[k][f] for f in FIELDS] for r in rows],axis=0)


def raw(rows,k):
    by = split(rows,'work')
    return dict(cadences=len(rows),works=len(by),movements=len(split(rows,'movement')),
                busiest_counts=Counter(max(v['attacks'] for v in r[k]['curves'].values()) for r in rows),
                voices=sum(len(r[k]['curves']) for r in rows),quality=Counter(r['quality'] for r in rows),
                attacks=sum(v['attacks'] for r in rows for v in r[k]['curves'].values()),
                folds=Counter(r['fold'] for r in rows), marks=Counter(r['mark'] for r in rows),
                summary=stats(rows,k).round(5).tolist(),
                balanced=np.mean([stats(rs,k) for rs in by.values()],axis=0).round(5).tolist())


def contrast(rows,k,mode,mi=False):
    works = {}
    cells = Counter()
    for work,wr in split(rows,'work').items():
        moves = []
        for movement,mr in split(wr,'work' if mode=='work' else 'movement').items():
            pairs = []
            for _,cell in split(mr,'duration' if mode=='duration' else 'work').items():
                arms = [[r for r in cell if r['kind']=='HC' and (r['descending_mi'] or not mi)],
                        [r for r in cell if r['kind']=='tonic']]
                if all(arms):
                    pairs.append([stats(arm,k) for arm in arms])
                    cells.update(hc=len(arms[0]),tonic=len(arms[1]),cells=1)
            if pairs:
                cells['groups'] += 1
                moves.append(np.mean(pairs,axis=0))
        if moves:
            works[work] = np.mean(moves,axis=0)
    if not works:
        return dict(works=0)
    x = np.array(list(works.values()))
    d = x[:,0,:]-x[:,1,:]
    means = x.mean(axis=0)
    ci = None
    if len(x)>=3:
        ids = np.random.default_rng(SEED).integers(len(x),size=(10000,len(x)))
        ci = np.percentile(d[ids].mean(axis=1),[2.5,97.5],axis=0).round(5).tolist()
    return dict(works=len(x),paired=cells,means=means.round(5).tolist(),difference=d.mean(axis=0).round(5).tolist(),
                ratio=[round(a/b,5) if b else None for a,b in zip(*means)],
                positive=(d>1e-10).sum(axis=0).tolist(),negative=(d< -1e-10).sum(axis=0).tolist(),ci=ci,
                per_work={w:v.round(5).tolist() for w,v in works.items()})


def report(rows):
    data = {}
    for k in ('one','two','after'):
        eligible = [r for r in rows if r[k]]
        views = split(eligible,'kind')
        mi = [r for r in views.get('HC',[]) if r['descending_mi']]
        if mi:
            views['descending_mi'] = mi
        data[k] = dict(raw={name:raw(rs,k) for name,rs in views.items()},
                       movement=contrast(eligible,k,'movement'),
                       duration=contrast(eligible,k,'duration'),
                       work=contrast(eligible,k,'work'),
                       descending_mi=contrast(eligible,k,'movement',True))
    return data


def run():
    DEST.mkdir(parents=True,exist_ok=True)
    metrics = dict(fields=list(FIELDS),order=['HC','tonic'],seed=SEED,sha256={
        p.name:sha256(p.read_bytes()).hexdigest() for p in
        [HERE/'PROTOCOL.md',Path(__file__),SPECIALS/'cadence_sources.py',SPECIALS/'cadence_source_tonal.py',FOLDS]})
    log = {}
    pooled = []
    for src in ['op01','op03','peri']:
        log[src] = {}
        rows = list(extract(src,log[src]))
        print(src,len(log[src]['files']),log[src]['counts'])
        metrics['sha256'][src+'.jsonl'] = write(DEST/(src+'.jsonl'),rows)
        metrics[src] = report(rows)
        if src!='peri':
            pooled.extend(rows)
        main = metrics[src]['one']['movement']
        print(src,main['paired'],main['difference'][0])
    # Explicitly exploratory. The primary decision is by collection, as in PROTOCOL.md.
    metrics['exploratory'] = {
        label:{k:{mode:contrast([r for r in pooled if r[k] and len(r[k]['curves'])>=required], k, mode)
                  for mode in ('movement','duration')} for k in ('one','two','after')}
        for label,required in [('pooled_corelli',1),('two_violins',2)]}
    (DEST/'sources.json').write_text(json.dumps(log,indent=2)+'\n')
    (DEST/'summary.json').write_text(json.dumps(metrics,indent=2)+'\n')
    # Keep each numeric vector on one line in the portable aggregate report.
    pretty = re.sub(r'\[\s*[-.0-9n][-.0-9nul,\s]*\]',
                    lambda m:json.dumps(json.loads(m[0])),json.dumps(metrics,indent=2))
    (HERE/'results.json').write_text(pretty+'\n')


if __name__ == '__main__':
    run()
