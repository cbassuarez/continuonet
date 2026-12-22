"""MR08. A musical comparison on the exact written and performed bass from MR07."""
from close_example import (music,OUT as PREV,check,BASS,Q,notes,item,organize,record,
                           rendered,store,r,save,adapter,keyaudit)
from listen import gain
from cadence_span import ending
from copy import deepcopy
import numpy as np
import json,sys

OUT=PREV.parent/'micro-08'


def shape(base,variant):
    p=deepcopy(base)
    if variant=='previous':return p
    assert variant in ('sustain','line')
    whole=variant=='line'
    def note(m,a,b):item(p,m,a,b)
    def match(m,a):
        hit,=[n for n in p['actions'] if n['m']==m and abs(n['on']-a)<.002]
        return hit
    def remove(m,a):p['actions'].remove(match(m,a))
    # Preserve the movement towards the leading tone in the sustained control.
    # Keep one A across the change, and F and the upper D across the next.
    remove(69,21.045);remove(65,24.045);remove(62,24)
    match(69,18.045)['end']=22.33 if whole else 23.93
    match(65,21)['end']=26.90
    match(74,21)['end']=24.81
    match(64,18)['end']=20.979
    if not whole:
        max((n for n in p['actions'] if n['m']==73 and n['on']<21),key=lambda n:n['on'])['end']=21.
    else:
        # An upper D is reached over G, stays while A arrives, then resolves
        # into C sharp. The last six changes take their time from the next D.
        p['actions']=[n for n in p['actions'] if n['bass'] or not (
            17<=n['on']<18 or (18<=n['on']<21 and n['m'] in (73,74)))]
        note(70,17,17.248);note(72,17.265,17.512);note(74,17.532,18.757)
        _,sec=record.clock(p)
        dt=sec(19)-sec(18)
        keys=[73,74]*3+[73]
        ts=ending(keys,round(18.757*Q),21*Q,74,lambda x:x*dt/Q,lambda s:round(s*Q/dt),
                  adapter.model(),[122209,8],.661)
        assert ts
        for i,(m,t) in enumerate(zip(keys,ts,strict=True)):
            u=ts[i+1]-round(.014*Q/dt) if i+1<len(ts) else 21*Q
            note(m,t/Q,u/Q)
        # The inner A resumes the previous bar's small B flat–A inflection.
        # It begins the next phrase while the D above it is still ringing.
        note(70,22.38,22.632);note(69,22.66,23.037)
        note(67,23.061,23.481);note(69,23.515,23.963)
        match(70,24.1)['on']=24.011
    organize(p)
    return p


def inspect(p,variant,base):
    data,proof=check(p,'minor','dominant')
    if variant=='previous':assert data==(PREV/'minor-dominant.mid').read_bytes()
    ns,tm,q=keyaudit.decode(data)
    assert [(a,b,m) for a,b,m,h in ns if not h]==[(a,b,m) for a,b,m,h in notes(base) if not h]
    assert record.clock(p)[0]==record.clock(base)[0]
    outside=lambda performance:[x for x in notes(performance) if x[0]<17*q or x[0]>=25*q]
    assert outside(p)==outside(base)
    sec=record.clock(p)[1]
    rh=[(a/q,b/q,m) for a,b,m,h in ns if h==2]
    stats=[]
    for pos in [18,21,24]:
        held=[m for a,b,m in rh if a<pos<b]
        last=max(b for a,b,m in rh if a<pos)
        attacks=[sec(a)-sec(pos) for a,b,m in rh if pos-3<=a<pos]
        stats.append(dict(at=pos,carry=held,all_up_ms=round(1000*max(0,sec(pos)-sec(last)),2),
                          last_attack_before_bass_ms=round(-1000*max(attacks),2)))
    if variant!='previous':
        assert 69 in stats[1]['carry'] and {65,74}<=set(stats[2]['carry'])
        assert any(m==73 and b==21 for a,b,m in rh)
        assert any(m==74 and a==21 for a,b,m in rh)
    if variant=='line':
        assert stats[0]['carry']==[74] and stats[1]['last_attack_before_bass_ms']<180
        assert sum(a>=18 and a<21 and m==74 for a,b,m in rh)==3
    return data,dict(attacks=len(ns),cadence=stats,**proof)


def main():
    base=music('minor','dominant')
    results={};sounds={}
    for k in ('previous','sustain','line'):
        p=shape(base,k)
        data,report=inspect(p,k,base)
        results[k]=report
        print(k,report['cadence'],flush=True)
        if '--render' in sys.argv:
            (OUT/(k+'.mid')).write_bytes(data)
            sounds[k]=rendered(p,data)
    if not sounds:return
    g=gain(list(sounds.values()))
    for k,x in sounds.items():
        assert np.max(abs(x[:r.frames(11.60)]-sounds['previous'][:r.frames(11.60)]))<2e-5
        results[k]['audio']=store(OUT/k,x*g,True)
    save(OUT/'study.json',results)


if __name__=='__main__':main()
