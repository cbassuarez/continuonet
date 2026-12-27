"""Descriptive comparisons with the frozen ordinary clock and external beat labels."""
from collections import Counter, defaultdict
import json
from math import exp, isclose, log
from statistics import mean
from types import SimpleNamespace
from zipfile import ZipFile

import numpy as np

import closing24 as clock
import fit
import cadence11

ASAP=fit.LOCAL/'pretrain/round-009/sources/asap.zip'
PIN='510857083c69ce8216a09d7b350119f34da4b4be88d2cb484d82312ba3cbfc54'


def incumbent(a,b,reference):
    # Isolated terminal fifth comparator. The score determines the final stack.
    assert (b['b']-a['b'])%12==5 and a['parts'][-1]['fam'] in ('53','_','7')
    assert b['family'] in ('_','53') and not b['multi']
    shared=len(set(a['parts'][-1]['tones']) & set(b['parts'][0]['tones']))
    x=np.array(cadence11.context(True,a['d'],b['d'],a['b'],b['b'],
        a['parts'][-1]['fam']=='7',b['accent'],shared,reference))
    row=dict(kind='authentic',level='terminal',strength=cadence11.strength('authentic','terminal'),
             approach_target=cadence11.values(x@cadence11.load()['approach']))
    return cadence11.Player.tempo(SimpleNamespace(clock={0:(None,row,'approach',x)}),0)


def contrast(m,rows,ends):
    w=fit.mass(rows)
    avg=lambda series:round(float(w@np.array(series)),7)
    old=np.log([incumbent(*ends[r['work']],r['ref']) for r in rows])
    y=np.array([r['y'] for r in rows])
    ans=dict(n=len(rows),scale=avg(np.exp(old)))
    for name in ('meter','tempo12','median'):
        raw=np.array([fit.forecast(m,r)[name] for r in rows])
        err=raw-y
        ans[name]={k:avg(abs(err+z)) for k,z in
                   dict(raw=0.,installed=old,learned=m['offset']['approach']).items()}
    return ans


def matched(m):
    check=json.loads((fit.PLAYER/'r024/manifest.json').read_text())
    for file in ('cadence11.py','models/cadence11.json'):
        assert check['files'][file]==fit.digest(fit.PLAYER/file)
    train,_=fit.load((1,2,3))
    test,_=fit.load((4,5))
    assert fit.fit(train)=={k:v for k,v in m.items() if k!='enabled'}
    ends={w:fit.corpus.prepare(s,fit.corpus.SIG[w])[-2:]
          for w,s in fit.corpus.scores(fit.ACORD).items()}
    out={}
    for work in (4,5):
        data=[r for r in test if r['work']==work]
        batch=[r for r in data if r['phase']=='approach']
        out[work]=entry=contrast(m,batch,ends)
        for field in ('pause','recur'):
            matches=[dict(r,phase='approach') for r in data if r['phase']=='body' and r[field]]
            entry[field]=fit.summarize(m,matches)
    omit=[]
    for player in sorted({r['player'] for r in test}):
        smaller=fit.fit(train,drop=player)
        rows=[r for r in test if r['player']==player and r['phase']=='approach']
        if rows:
            omit.append(fit.summarize(smaller,rows))
    return dict(terminal=out,omit_player=omit)


def beats(record):
    """Convert the last regular annotated pulses. Written tempo is irrelevant."""
    seq=record['midi_score_beats']
    perf=record['performance_beats']
    if not record['score_and_performance_aligned'] or len(seq)!=len(perf) or len(seq)<11:
        return 'alignment'
    sig=list(record['midi_score_time_signatures'].values())
    if len(sig)!=1:
        return 'meter'
    name,count=sig[0]
    n,d=map(int,name.split('/'))
    q=4*n/d/count
    if q!=clock.pulse(n,d,0.)[0]:
        return 'pulse'
    seq,perf=seq[-11:],perf[-11:]
    grid=[b-a for a,b in zip(seq,seq[1:])]
    if grid[0]<=0 or not all(isclose(t,grid[0],abs_tol=1.e-5) for t in grid):
        return 'irregular'
    labels=[record['midi_score_beats_type'].get(str(t)) for t in seq]
    actual=[record['performance_beats_type'].get(str(t)) for t in perf]
    if actual!=labels or set(labels)!={'db','b'}:
        return 'labels'
    start=labels.index('db')
    if any((label=='db')!=((i-start)%count==0) for i,label in enumerate(labels)):
        return 'bar'
    if any(y<=x for x,y in zip(perf,perf[1:])):
        return 'time'
    return [dict(start=i*q,length=q,cycle=0,n=n,d=d,beat=((i-start)%count)*q)
            for i in range(len(seq))],[(b-a)/q for a,b in zip(perf,perf[1:])]


def transfer(m):
    assert fit.digest(ASAP)==PIN
    with ZipFile(ASAP) as z:
        raw=json.loads(z.read(z.namelist()[0]+'asap_annotations.json'))
    stats=Counter()
    groups=defaultdict(lambda:defaultdict(list))
    for k,record in sorted(raw.items()):
        if not k.startswith('Bach/') or 'bwv_' not in k.lower():
            continue
        key=k.split('/')[2]
        assert key.startswith('bwv_')
        stats['seen']+=1
        item=beats(record)
        if isinstance(item,str):
            stats[item]+=1
            continue
        plan,periods=item
        stats['kept']+=1
        for phase,distance in (('approach',1),('preparation',2)):
            for shift in (0,2):
                i=len(plan)-1-distance-shift
                pred=clock.predict(plan,i,periods[:i])
                assert pred['phase']==('body' if shift else phase)
                err=log(pred['base']/periods[i])
                alt=err+m['offset'][phase]
                label=('displaced_' if shift else '')+phase
                groups[label][key].append(dict(meter=abs(err),corrected=abs(alt),bias=alt,
                                                coverage=abs(alt)<=m['radius'][phase]))
    result={}
    for phase,works in groups.items():
        assert sum(map(len,works.values()))==stats['kept']
        scores=[{k:mean(r[k] for r in rows) for k in rows[0]} for rows in works.values()]
        result[phase]=dict({k:round(mean(s[k] for s in scores),7) for k in scores[0]},
                           works=len(scores),wins=sum(s['meter']>s['corrected'] for s in scores))
    return dict(pin=PIN,count=stats,results=result)


if __name__=='__main__':
    m=clock.model()
    evidence=json.loads((fit.HERE/'checks.json').read_text())
    assert not m['enabled'] and evidence['clock_sha256']==fit.digest(fit.HERE/'clock.json')
    output=dict(acord=matched(m),piano=transfer(m),plan=fit.digest(fit.HERE/'SUPPLEMENT.md'))
    fit.save(fit.HERE/'supplement.json',output)
