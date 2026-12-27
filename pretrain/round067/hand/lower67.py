"""Reproduce the seven-tick false veto, the two interactions and cleanup after an exception."""
from pathlib import Path
import json,sys
from unittest.mock import patch
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from capture67 import jobs,earlier,pan,get

def test():
    spec=earlier.init('067')
    from r028 import ground28
    from r054 import ending54,flow54
    import reader,grips04
    initial=ground28.preserve_left
    original=ending54.finish
    cases=[]
    def inspect(p,i,events,skip):
        f=ground28.preserve_left
        result=original(p,i,events,skip)
        if not p.log[-1].get('fixedLower67')or not p.log[-1].get('ending54'):return result
        fixed=f(events,i)
        assert fixed==f(fixed,i)
        def group(seq,h):
            return sorted((t,u,m)for t,u,m,k,a,b in seq if k==h)
        assert group(fixed,'R')==group(events,'R')
        assert group(fixed,'L')==group(result,'L')
        if tuple(p.env.path[i])==(60,63,67) and p.a==17280:
            raw=[r for r in result if r[3]=='R']+[r for r in events if r[3]=='L']
            assert not grips04.feasible(p,i,raw) and grips04.feasible(p,i,result)
            scores=[]
            for ms in range(70,451,20):
                def moved(rows):
                    return [(p.a+p.kb.ticks(ms/1000) if h=='R'and m==63 else t,u,m,h,k,v)
                            for t,u,m,h,k,v in rows]
                scores.append([ms,grips04.feasible(p,i,moved(raw)),grips04.feasible(p,i,moved(result))])
            cases.append(dict(proposed=group(raw,'L'),fixed=group(result,'L'),hand=group(result,'R'),checks=scores))
        return result
    cfg=next(cfg for i,arm,cfg in jobs('ordinary')if i==4 and arm=='622003')
    with patch.object(ending54,'finish',inspect):
        reading=reader.chains(**cfg)
    assert ground28.preserve_left is initial and flow54.adjusted.get()is None
    chosen=reading['voicelines'][-1]['fixedLower67']
    heard=sorted((r['tick'],r['end'],r['pitch'])for r in reading['fingering']['assignments']if r['track']!=2 and r['tick']>=17280)
    assert sorted(chosen)==heard and any(v['fixed']==heard for v in cases)
    match=next(v for v in cases if v['fixed']==heard)
    assert match['proposed'][1][0]-heard[1][0]==7 and not any(v[1]for v in match['checks'])
    class Stop(Exception):pass
    def fail(p,i,events,skip):
        if ground28.preserve_left is not initial and i==len(p.env.sl)-1:
            raise Stop
        return original(p,i,events,skip)
    with patch.object(ending54,'finish',fail):
        try:reader.chains(**cfg)
        except Stop:pass
        else:raise AssertionError('test did not enter schedule')
    assert ground28.preserve_left is initial and flow54.adjusted.get()is None
    assert ground28.keybed.Bed.commit.__module__=='keybed'
    assert reader.verified54(reader.chains(**cfg))==reader.verified54(reading)
    result=dict(archive=spec['after_sha256'],midi=reading['round024']['sha256'],released=True,matched=match)
    (D/'lower.json').write_text(json.dumps(result,indent=1)+'\n')
    print(match['fixed'],sum(v[2]for v in match['checks']))
if __name__=='__main__':test()
