"""Sensitivity analyses. No comparison here changes the frozen screen or fit."""
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
from random import Random
import sys,json
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import learn28 as roll
from sign28 import hosts,train,evaluate,fit26,law26
from stream28 import ROOT,dump
import numpy as np


def variants(rows):
    """Cross-edition disagreement on locally unique, identical triples of upper grip descriptors."""
    matches=Counter()
    groups=defaultdict(list)
    for f in rows:
        if f['source']!='prior' and f.get('grips') and f.get('reject') in (None,'whole duplicate','edition overlap'):
            groups[f['group']].append(f)
    by={}
    for name,files in groups.items():
        if not any('reject' in f for f in files):
            continue
        keys=defaultdict(list)
        for f in files:
            seq=roll.read(f)[1]
            signatures=[tuple(v[:8]) for v in seq]
            ids=defaultdict(list)
            for i in range(1,len(seq)-1):
                ids[tuple(signatures[i-1:i+2])].append(seq[i][-2])
            for k,v in ids.items():
                if len(v)==1:
                    keys[k].append(('reject' in f,v[0]))
        counts=Counter()
        for vals in keys.values():
            if not {a for a,b in vals}=={False,True}:
                continue
            counts['aligned']+=1
            if any(b for a,b in vals):
                counts['any_mark']+=1
                if not all(b for a,b in vals):
                    counts['mixed']+=1
        if counts:
            by[name]=counts
            matches.update(counts)
    return dict(total=matches,by_group=by)


def coverage(rows):
    prior_data=(ROOT/'pretrain/round025/dances/sources.json').read_bytes()
    assert sha256(prior_data).hexdigest()=='11b8ade34973d4e5cd1d9d956a3aa77d61c11d31bec4384a0a2b428365f06830'
    prior=json.loads(prior_data)
    ids={r['file'] for r in rows if r['source']=='pdmx' and 'reject' not in r}
    assert not ids&set(prior['credits'])
    ledger={}
    for tag,fs in [('old',[r for r in rows if r['source']=='prior' and r['split']=='train']),
                   ('added',[r for r in rows if r['source']!='prior' and 'reject' not in r and r['split']=='train']),
                   ('held',[r for r in rows if r['source']!='prior' and 'reject' not in r and r['split']=='test'])]:
        z=ledger[tag]=dict(kept=len(fs),useful=sum(bool(r['grips'] or r['signs']) for r in fs))
        for k in ('grips','marked','signs','marks'):
            z[k]=dict(groups=len({r['group'] for r in fs if r[k]}),files=sum(bool(r[k]) for r in fs),
                      examples=sum(r[k] for r in fs))
    return dict(r025_credits_overlap=[],r025_screened_only=sorted(ids&set(prior['excluded'])),banks=ledger)


def stress(files):
    rows=roll.collect(files)
    new=[r for r in rows if r[0]['source']!='prior' and r[0]['split']=='train']
    old=[r for r in rows if r[0]['source']=='prior' and r[0]['split']=='train']
    xs=[r for r in rows if r[0]['composer']=='Chopin']
    models=json.loads((HERE/'weights.json').read_bytes())['weights']
    models['prior_only']=roll.fit(old,roll.matrix(old),'full')
    models['combined']=roll.fit(old+new,roll.matrix(old+new),'full')
    minus=[r for r in new if r[0]['composer']!='Liszt']
    models['no_Liszt']=roll.fit(minus,roll.matrix(minus),'full')
    result={}
    for subset,selected in [('all',xs),('no_op10',[r for r in xs if r[0]['group']!='Chopin-Op10']),
             ('single_hand_proxy',[r for r in xs if not r[1][-1] and roll.roll28.eligible(r[1])])]:
        result[subset]=roll.metrics(selected,models)
    return result


def shuffle_test(files):
    """A stronger permutation holds each training edition and exact host duration fixed."""
    panel=defaultdict(lambda:defaultdict(list))
    prepared=defaultdict(list)
    for r in files:
        if r['source']=='prior' or not r['signs']:
            continue
        if r['split']=='train':
            by=defaultdict(list)
            for a,b in zip(roll.read(r)[0],hosts(r),strict=True):
                by[a[4]].append(b)
            prepared[r['group']].extend(by.values())
        elif r['composer']=='Schumann':
            panel['Schumann'][r['group']].extend(hosts(r))
            panel[r['source']][r['group']].extend(hosts(r))
            if r['group']!='Schumann-Op68':
                panel['no_candidate_overlap'][r['group']].extend(hosts(r))
    models=train(files)
    full={k:evaluate(groups,models) for k,groups in panel.items()}
    rng=Random(280514)
    test=panel['Schumann']
    buckets=sorted({t for entries in test.values() for t,y in entries})
    idx={t:i for i,t in enumerate(buckets)}
    def assess(head):
        p=np.array([law26.probabilities(head,t)[1] for t in buckets])
        loss=[]
        for entries in test.values():
            nll=[-np.log(p[idx[t]] if y else 1-p[idx[t]]) for t,y in entries]
            loss.append(np.mean(nll))
        return float(np.mean(loss))
    real=assess(models['expanded'])
    assert abs(real-full['Schumann']['scores']['expanded']['loss'])<1e-7
    null=[]
    from copy import deepcopy
    for _ in range(32):
        head=deepcopy(models['old'])
        for group,items in sorted(prepared.items()):
            examples=[]
            for vs in items:
                y=[b for t,b in vs]
                rng.shuffle(y)
                examples.extend((t,b) for (t,_),b in zip(vs,y,strict=True))
            fit26.accumulate(head,examples,2)
        null.append(assess(head))
    return dict(by_archive=full,conditioned_shuffle=dict(repeats=len(null),actual=real,
                mean=float(np.mean(null)),minimum=min(null),at_least_as_good=sum(v<=real for v in null)))


def main():
    rows=json.loads((HERE/'ledger.json').read_bytes())
    files=roll.ledger()
    report=dict(alignment=variants(rows),overlap=coverage(rows),roll=stress(files),sign=shuffle_test(files))
    print(report['alignment']['total'],report['overlap'])
    for n,r in report['roll'].items():
        print(n,r['marked'],r['matched_groups'],[(k,round(v['loss'],4),v['matched_accuracy']) for k,v in r['scores'].items()])
    print(report['sign']['conditioned_shuffle'])
    dump(HERE/'sensitivity.json',report)


if __name__=='__main__':
    main()
