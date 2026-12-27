"""Stress the elapsed clock across changing tempi, using a real Bed at 960 PPQ."""
from pathlib import Path
from types import SimpleNamespace as Obj
from statistics import median
import json, sys
D=Path(__file__).resolve().parent
L=D.parents[1]/'local/round063'
sys.path.insert(0,str(D.parent))
from round054.regression import capture as audit
seal=audit.read(D/'candidate.json')
audit.check(L/seal['source'],'063',seal['after_sha256'])
from r059 import free59
from keybed import Bed, MS
from r054 import flow54
periods=(420100,508000,633551,705113,733910,917090,1100000,1231448)

def sweep(seed,mode,bridge):
    kb=Bed()
    player=Obj(kb=kb,env=Obj(seed=seed))
    old=None
    start=0
    intervals=[]
    active=[]
    request=dict(event=0,count=16,mode=mode,bridge=bridge)
    for j in range(16):
        d=(3.,2.5,2.,4.,1.875,2.75,3.5)[(seed+j)%7]
        kb.begin(dict(on=start,d=d),j,periods[(seed+3*j)%8])
        player.a,player.b=kb.start,kb.stop
        ts,carry=free59.run(player,request,old,j)
        assert len(ts)>=6 and ts==sorted(set(ts))
        assert player.a<=ts[0]<ts[-1]<player.b and (not j or ts[0]>player.a)
        pitch=[(60,64,67,64)[k%4] for k in range(len(ts))]
        seq=flow54.articulate(ts,kb.stop,pitch,kb,gate=1.92,final=j==15)
        assert seq and all(kb.sec(u-t)>=.033 for t,u,*_ in seq)
        if j:
            delta=(kb.abs(ts[0])-active[-1])/MS
            assert delta>60 and (bridge!='repeat' or j>1 or delta>=146)
            intervals.append(delta)
        active.extend(kb.abs(t) for t in ts)
        old=dict(carry59=carry)
        kb.time=kb.abs(kb.stop)
        start+=d
    allgaps=[(y-x)/MS for x,y in zip(active,active[1:])]
    assert min(allgaps)>60 and max(allgaps)<=236 and median(allgaps)<100
    pairs=[x+y for x,y in zip(allgaps,allgaps[1:])]
    assert min(pairs)>=146
    return min(pairs),len(active),min(allgaps),max(allgaps),median(allgaps),len(intervals)

def main():
    x=[sweep(seed,mode,bridge) for mode in flow54.MODES for bridge in (None,'repeat','neighbor') for seed in range(32)]
    report=dict(minPair=min(r[0]for r in x),clock_only=True,player=seal['checkpoint'],runs=len(x),boundary_gaps=sum(r[-1] for r in x),
                strikes=sum(r[1] for r in x),min_ms=min(r[2] for r in x),max_ms=max(r[3] for r in x),
                median_ms=median(r[4] for r in x))
    (D/'stress.json').write_text(json.dumps(report,indent=1)+'\n')
    print(report)
if __name__=='__main__':main()
