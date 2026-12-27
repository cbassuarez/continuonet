"""Measure changes in heard timing and isolate the role of continuous pace variation."""
from pathlib import Path
from types import SimpleNamespace as Obj
from statistics import median
import json,sys,numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'pace'))
from describe63 import heard,contour,quartiles
sys.path.insert(0,str(D))
from panel import earlier,recover,spec
def test():
    earlier.init('063')
    from r063 import motor63
    from r060 import motion60
    from keybed import Bed,MS
    from r059 import free59
    assert free59.run is motor63.run
    # No changes to the checkpoint. These controls measure the clock alone.
    def replay(seed,arm):
        plan=dict(event=0,count=3,mode='wave',bridge=None)
        kb=Bed()
        player=Obj(env=Obj(seed=seed),kb=kb)
        start=0;prev=None
        results=[]
        for j,(d,tempo)in enumerate([(3.,661831),(3.,808325),(3.,603925)]):
            kb.begin(dict(on=start,d=d),j,tempo)
            player.a,player.b=kb.start,kb.stop
            ts,carry=motor63.run(player,plan,prev,j)
            prev=dict(carry59=carry)
            hits=[kb.abs(t)/MS for t in ts]
            gg=np.diff(hits)
            assert min(gg)>60 and min(gg[1:]+gg[:-1])>=146
            results.append(gg if arm!='constant' else np.full_like(gg,np.median(gg)))
            start+=d;kb.time=kb.abs(kb.stop)
        return results
    def report(series):
        def measures(g):
            w=np.lib.stride_tricks.sliding_window_view(g,4).mean(-1)
            return [np.median(g),np.diff(np.percentile(g,[25,75]))[0],np.ptp(w),
                    np.median(abs(np.diff(g))),np.mean(g<77),np.percentile(w,90)-np.percentile(w,10)]
        a=np.array([measures(g)for g in series])
        return dict(n=len(series),ms={k:quartiles(column)for k,column in zip(
            ('center','iqr','swing4','local','fastShare','centralChange'),a.T,strict=True)})
    original=motor63.drift
    results={}
    try:
        for arm in ['constant','narrow','broader','phrase']:
            motor63.drift=original if arm=='phrase'else lambda *args:0.
            if arm=='narrow':
                from r063 import motor63 as m
                fn=m.shape
                m.shape=lambda seed,start,mode,times,*args:times
            try:
                segments=[x for seed in range(631001,631201)for x in replay(seed,arm)]
                results[arm]=report(segments)
            finally:
                if arm=='narrow':m.shape=fn
    finally:motor63.drift=original
    return results

def compare():
    data={}
    for panel in ('long','ordinary','fresh'):
        old,new=(recover(v,panel)for v in ('062','063'))
        matched=[i for i,(a,b)in enumerate(zip(old,new,strict=True))if 'roll'in a.get('trace',{})and 'roll'in b.get('trace',{})]
        data[panel]={'before':heard([old[i]for i in matched]),'after':heard([new[i]for i in matched]),'allNew':heard(new)}
        r=data[panel]
        for unit in ['all','eight','twelve']:
            a,b=(r[side][unit]['metrics'] for side in ('before','after'))
            print(panel,unit,'median and variability',[(k,a[k][2],b[k][2])for k in ('center','iqr','swing4','local')])
            if panel=='ordinary'and unit in ('all','twelve'):
                assert 78<=b['center'][2]<=98 and all(b[k][2]>=2*a[k][2]for k in ('iqr','swing4'))
    controls=test()
    print('controls',[(k, {n:v[2]for n,v in q['ms'].items()})for k,q in controls.items()])
    return dict(archive=spec('063')['after_sha256'],panels=data,controls=controls)
if __name__=='__main__':
    out=compare()
    (D/'variation.json').write_text(json.dumps(out,indent=1)+'\n')
