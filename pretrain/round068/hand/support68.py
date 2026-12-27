"""Distinguish a complete preparation from one sustained into the new bass."""
from pathlib import Path
import sys,json
from collections import Counter
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from capture68 import earlier,pan
from motion.audit import clock,start
import contrast68,later68,transfer68

def examine(r):
    from r054.support54 import windows
    (j,(third,low,high)),=r['support'].items()
    i=int(j)
    a,b=r['slots'][i:i+2]
    h=r['rows']
    ms=clock(r)
    at=start(b)
    tone,=[m for m in a['voicing'] if m%12==b['b']%12]
    t,u,_,_=[x for x in pan.keys(h) if x[3]==2 and x[2]==tone and x[0]<at<x[1]][0]
    before,after=windows(h,a),windows(h,b)
    full=max([0]+[ms(x,y) for x,y in before])
    right=max([0]+[ms(x,y) for x,y in after])
    def held(spans):
        return max([0]+[ms(max(t,x),min(u,y)) for x,y in spans])
    assert abs(held(before)-low)<1.e-6 and abs(held(after)-high)<1.e-6
    return dict(third=third,approach=full,arrival=right,carried=low,retained=high,
                pitch=tone,lead=ms(t,at),tail=ms(at,u))
def run():
    spec=earlier.init('068')
    data={}
    for name,study in [('contrast',contrast68),('later',later68)]+[(k,transfer68.Panel(k))for k in transfer68.T]:
        counts=Counter()
        exceptions={}
        for a,b in zip(study.get('067'),study.get('068'),strict=True):
            if not a.get('support'):continue
            early,now=map(examine,(a,b))
            assert early==now
            counts.update(calls=1,full=now['approach']>=80,any=now['approach']>0,carried=now['carried']>=80,
                          resolved=now['retained']>=80,arrival=now['arrival']>=80)
            if min(now['carried'],now['retained'])<80:exceptions[str(a['i'])+'-'+a['arm']]=now
        print(name,counts)
        data[name]=dict(counts=counts,exceptions=exceptions)
    report=dict(archive=spec['after_sha256'],panels=data)
    (D/'support.json').write_text(json.dumps(report,indent=1)+'\n')
if __name__=='__main__':run()
