"""Transient release probes. Never patch a listening archive or any deployment."""
from pathlib import Path
from unittest.mock import patch
import sys,json
D=Path(__file__).resolve().parent
sys.path[:0]=[str(D),str(D.parent/'round095'),str(D.parent/'round092')]
from rests96 import report,digest
from audit95 import clock
from dense92 import read,requests
from capture92 import run,measure
def probes():
    z=report()
    assert z==json.loads((D/'releases.json').read_bytes()) and z['double']['n']==0
    old,now=map(read,('089','095'))
    cases={str(p['seed']):p for p in requests()if p['seed']in(926939,927603,928572)}
    spec=run.init('095')
    import reader
    from r092 import room92
    place=room92.place
    def lift(p,i,events,branch):
        result=place(p,i,events,branch)
        if result is branch:return result
        label=p.log[-1]['room92']
        a,b,c=label['now'];onset=label['support']
        if not any(h=='R'and k=='resolution'and x<a and y>c for x,y,m,h,k,t in events):return result
        if not any(h=='R'and x==onset and y>c for x,y,m,h,k,t in events):return result
        kb=p.kb
        first=label['oldOff'][0]
        floor=onset+kb.ticks(.014)
        if cap is not None:floor=max(floor,b-kb.ticks(cap*.001))
        u=min(label['newOff'][0],max(first,floor))
        if branch['keys'][0]%12 in p.env.sl[i].must and u-a+label['newOff'][2]-c<.205*(p.b-p.a):
            return result
        r=result['events'][0]
        result['events'][0]=(a,u,*r[2:])
        label['newOff'][0]=u
        return result
    out={}
    for key,cfg in cases.items():
        a=old[key];b=now[key]
        row=out[key]={}
        for arm,cap in [('connected',0),('shortLift',z['many']['gapMs'][-1]),('heldUnder',None)]:
            with patch.object(room92,'place',lift):
                sample=measure(cfg)
            if not cap and cap is not None:assert sample['midi']==b['midi']
            segment=next(s for s in sample['segments']if 'room92'in s)
            counts=clock(a,sample)
            row[arm]=dict(hash=sample['midi'],beforeMs=segment['small']['stagger'],
                clearance=segment['small']['clear'],bassAttackMs=counts['bassOnMs'],
                bassReleaseMs=counts['bassOffMs'],fingers=counts['rightFinger'])
    return dict(plan=z['plan'],data=digest(D/'releases.json'),source=digest(Path(__file__)),
        archive=spec['after_sha256'],cases=out)
if __name__=='__main__':
    x=probes()
    for c,items in x['cases'].items():
        print(c,[(k,r['beforeMs'],r['bassReleaseMs'],r['fingers'])for k,r in items.items()])
    (D/'probe.json').write_text(json.dumps(x,indent=1)+'\n')
