"""Recompute which pulses were remembered from the output pitches and the printed low part."""
import sys,json
from pathlib import Path
from collections import Counter
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from batch71 import *
UNIT=960
BAR=3*UNIT
law=json.loads((D.parent/'phrase70.json').read_bytes())

def pulse(ns,at,limit=240,share=60):
    hits=[]
    group=[(t,u)for t,u,m,h in ns if h==2 and 0<=t-at<=limit]
    onset={t for t,u,m,h in ns if h==2 and at<=t<at+UNIT}
    if len(group)>1:
        a=min(t for t,u in group)
        shared=min(u for t,u in group)-max(t for t,u in group)
        if a-at<120 and shared>=share:onset={a}|{t for t in onset if t>at+limit}
    for n in sorted(onset):
        if not hits or n-hits[-1]>=110:hits.append(n)
    inside=sum(n-at>119 for n in hits)
    # 120 ticks falls at 1.5 bins and rounds to 2.
    return [int(any(n-at<120 for n in hits)),int(inside>0),int(inside>1),
            int(any(h==2 and t<at<u for t,u,m,h in ns))]

def evidence(r,index,c,prior=None):
    ns=pan.keys(r['rows'])
    slots=r['slots']
    bass=[(start(s),round(s['d']*UNIT),s['b'])for s in slots if not s['part']]
    if prior:
        cut=prior['hand']['body']['physical']['cut']
        heard=[(v['tick']-cut,v['end']-cut,v['pitch'],v['track'])for v in prior['hand']['body']['physical']['rows']]
        ns=heard+ns
        bass=[(start(s)-cut,round(s['d']*UNIT),s['b']) for s in prior['slots']if not s['part']and start(s)<cut]+bass
    now=c['at'];ref=c['reference']
    first=now-now%BAR;former=ref-ref%BAR
    assert now==start(slots[index])and now%UNIT==0 and ref%BAR==now%BAR and now-ref>=4*BAR
    assert c['external']==(ref<0)
    def shape(s):
        line=[(a-s,d,m)for a,d,m in bass if s<=a<s+2*BAR]
        assert sum(v for t,v,m in line)==2*BAR and len({m for t,v,m in line})>=2
        root=line[0][2]
        return root,[(t,d,m-root)for t,d,m in line]
    (prev,left),(current,right)=map(shape,(former,first))
    assert left==right
    span=sum(former<=t<first for t,d,m in bass)
    assert span==c['events']
    for t,d,m in bass:
        if former<=t<now:assert any(a==t and h==0 and m==pitch for a,b,pitch,h in ns)
    x=[1,now-first==UNIT,now-first==2*UNIT,True,any(now<t<now+UNIT for t,d,m in bass),
       now-ref>=8*BAR,span>=8,prev==current]
    for x0 in (now-3*UNIT,now-2*UNIT,now-UNIT,ref):x.extend(pulse(ns,x0))
    v=c['input']
    difference=[i for i,(a,b)in enumerate(zip(x,v,strict=True))if a!=b]
    value=sum(a*b for a,b in zip(v,law['weights'],strict=True))*law['scale']
    assert value==c['delta']
    assert c['activity']==pulse(ns,now)
    return difference
