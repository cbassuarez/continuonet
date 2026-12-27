"""Capture only the surviving head-1 return values on R027's 64 exercise takes."""
from collections import Counter
from contextlib import contextmanager
from pathlib import Path
from statistics import mean,median
import sys,json

sys.path.insert(0,str(Path(__file__).resolve().parent))
from base import HERE,ROOT,OUT,PINS,cue,net,write
from marginal import coupled,tilted,chance,needed
from r024.strokes import strokes24
import reader,voice14
import numpy as np


@contextmanager
def observe():
    # Retain the probability object itself. Two retries may round to the same vector.
    monitor=sys.monitoring
    code=voice14.Player.decide14.__code__
    seen={}
    def resolved(frame_code,offset,answer):
        f=sys._getframe(1).f_locals
        if f['head']==1 and len(answer[1])==3:
            k,prob=answer
            seen[id(prob)]=(prob,k,f['self'].random14,f['i'],tuple(f['logits'].tolist()))
    monitor.use_tool_id(3,'R030 gate observation')
    try:
        monitor.register_callback(3,monitor.events.PY_RETURN,resolved)
        monitor.set_local_events(3,code,monitor.events.PY_RETURN)
        yield seen
    finally:
        monitor.set_local_events(3,code,0)
        monitor.register_callback(3,monitor.events.PY_RETURN,None)
        monitor.free_tool_id(3)


def moments(z,x,j,d,seed,slot):
    k=j-d
    def altered(flag):
        return [*x[:k],[flag-.5,*x[k][1:]],*x[k+1:j]]
    left,right=altered(0),altered(1)
    old=int(x[k][0]+.5)
    assert (left,right)[old]==x[:j] and left[-4:]==right[-4:]
    corrections=[net.score(seq,d,'full') for seq in (left,right)]
    scores=[tilted(z,c) for c in corrections]
    original=scores[old]
    controls={}
    muted={}
    for mode in net.MODES[1:]:
        u,v=(net.score(seq,d,mode) for seq in (left,right))
        assert u==v
        a,b=tilted(z,u),tilted(z,v)
        muted[mode]=coupled(a,b)['switch']
        assert muted[mode]==0
        controls[mode]=coupled(original,a)['switch']
    g=coupled(*scores)
    samples=np.random.default_rng([seed,slot,14001]).gumbel(size=3)
    wins=[int(np.argmax(samples+row)) for row in scores]
    return dict(old=old,correction=corrections,delta=corrections[1]-corrections[0],
                any=g['switch'],ornament=g['enter'][2]+g['leave'][2],winners=wins,
                vs_no_correction=coupled(original,z)['switch'],controls=controls,muted=muted)


def take(name,seed,counts):
    text,bpm=cue.CASES[name]
    cfg=dict(text=text,bpm=bpm,key='C',meter='2/2',seed=seed,instrument='harpsichord',
             school='continuo',passes=3,finish='C3*4')
    with observe() as seen:
        p=reader.chains(**cfg,repeat={'trace':True})
    src,_,_,bass,x=cue.read(p)
    original=reader.chains(**cfg)
    assert reader.verified27(original)==reader.verified27(p)
    assert p['fingering']['assignments']==original['fingering']['assignments']
    counts['takes']+=1
    targets={}
    for v in p['voicelines']:
        for e in v.get('echo25',()):
            j,d=e['event'],e['lag']
            prob,k,s,i,z=seen[id(v['entry_probs'])]
            assert prob is v['entry_probs'] and seed==s and v['slot']==i
            assert next(r['chosen'] for r in v['priority05'] if r['head']==1)==k
            noise=np.random.default_rng([s,i,14001]).gumbel(size=3)
            assert int(np.argmax(noise+z))==k and voice14.soft(np.array(z)).round(5).tolist()==prob
            values=moments(z,x,j,d,seed,i)
            assert e['observed']['flag']==values['old']
            row=dict(case=name,seed=seed,source=src,event=j,slot=i,lag=d,logits=z,
                     strokes=[],same_flag=[],**values)
            targets.setdefault(j-d,[]).append(row)
    for k,items in targets.items():
        slot,=[i for i,s in enumerate(p['structure']) if s['event']==k]
        lo,hi=[r[0] for r in bass[k:k+2]]
        for mode in strokes24.MODES:
            if mode in ('off','redistribute'):
                continue
            try:
                strokes24._group(p,slot,mode)
            except strokes24.Decline:
                continue
            counts['requested']+=1
            q=strokes24.apply(p,mode,event=k)
            if not q['strokes24']['applied']:
                continue
            counts['accepted']+=1
            stamp,_,_,new_bass,y=cue.read(q)
            assert stamp!=src and bass==new_bass and x[:k]==y[:k] and x[k+1:]==y[k+1:] and x[k][1:]==y[k][1:]
            strict=cue.witness(p,lo,hi)==cue.witness(q,lo,hi)
            field='same_flag' if x[k][0]==y[k][0] else 'strokes'
            counts[field]+=1
            for r in items:
                d,j=r['lag'],r['event']
                if field=='same_flag':
                    assert x==y
                for hist in (x,y):
                    chosen=int(hist[k][0]+.5)
                    assert net.score(hist[:j],d,'full')==r['correction'][chosen]
                u,v=[tilted(r['logits'],net.score(hist[:j],d,'full')) for hist in (x,y)]
                switch=coupled(u,v)['switch']
                assert switch==(0. if field=='same_flag' else r['any'])
                r[field].append(dict(mode=mode,strict=strict,stamp=stamp,switch=switch))
        yield from items


def estimate(rows):
    unique={}
    for r in rows:
        unique.setdefault((r['seed'],r['slot']),r)
    qty={}
    for key in ('any','ornament','vs_no_correction','cue-muted','timing','recent','prior-muted'):
        p=[r[key] if key in r else r['controls'][key] for r in unique.values()]
        qty[key]=dict(mean=mean(p),median=median(p),maximum=max(p),expected=sum(p),
                      detect=chance(p),n80=needed(mean(p),.8),n95=needed(mean(p),.95))
    return dict(events=len(rows),draws=len(unique),changed_seeded=sum(r['winners'][0]!=r['winners'][1] for r in unique.values()),
                old_active=sum(r['old'] for r in unique.values()),
                delta=mean(r['delta'] for r in unique.values()),scores=qty)


def main():
    counts=Counter()
    rows=[]
    for case in ('steps','long'):
        for seed in range(25121,25153):
            rows.extend(take(case,seed,counts))
            if seed%8==0:
                print(case,seed,counts,len(rows),flush=True)
    strict=lambda r:sum(x['strict'] for x in r['strokes'])
    # Recover all original R027 accepted labels and the same source/target MIDI.
    pairs=json.loads((ROOT/'local/round027/earlier/pairs.json').read_bytes())
    lookup={(r['case'],r['seed'],r['target'],r['lag'],r['mode']):r for r in pairs}
    for r in rows:
        for v in r['strokes']:
            ref=lookup.pop((r['case'],r['seed'],r['event'],r['lag'],v['mode']))
            assert ref['strict']==v['strict'] and r['source']==ref['source'] and v['stamp']==ref['stroke']
            assert ref['correction']==r['correction'] and ref['draws']==[[k] for k in r['winners']]
    assert not lookup and sum(map(strict,rows))==32 and len(rows)==239
    assert counts==Counter(takes=64,requested=49,accepted=32,strokes=28,same_flag=4)
    groups={}
    for lag in (8,16):
        active=[r for r in rows if r['lag']==lag]
        sub=[r for r in active if strict(r)]
        by=groups[lag]=dict(all=estimate(active),strict=estimate(sub),strict_pairs=sum(map(strict,sub)),
             same_flag_pairs=sum(len(r['same_flag']) for r in active),
             same_flag_switch=max(v['switch'] for r in active for v in r['same_flag']),
             muted_pair_switch=max(v for r in active for v in r['muted'].values()),
             strict_by_seed=len(set(r['seed'] for r in sub)))
        for case in cue.CASES:
            by[case]=estimate([r for r in active if r['case']==case])
        print(lag,by['strict']['scores']['any'])
    write(OUT/'events.json',rows)
    write(HERE/'gates.json',dict(pins=PINS,counts=counts,by_lag=groups))


if __name__=='__main__':
    main()
