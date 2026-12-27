"""Measure the third at a fixed instant and its actual arrival and return."""
from pathlib import Path
from collections import Counter
import json,sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'round080'))
from assess80 import read,pan,path

def third(t,rows):
    """Evidence for an early ornamented third, independent of event tags."""
    a,b=t['join'],t['end']
    ms=t['ring']/(b-a)
    pc=t['root']%12
    degree=t['degree']
    upper=sorted((max(z['tick'],a),min(z['end'],b),z['pitch'])for z in rows
                 if z['tick']<b and z['end']>a and z['track']==2)
    bass=any(z['track']==0 and z['tick']==a and z['pitch']==t['root']for z in rows)
    notes=[n for n in upper if (n[2]-pc)%12==degree]
    strict=any(l<=a+(b-a)//5<u for l,u,_ in notes)
    mixed=any((n-pc)%12==7-degree for _,_,n in upper)
    def elapsed(n):return round(ms*n,2)
    first,release,m=notes[0]if notes else (b,b,None)
    returns=[(x,u)for x,u,k in notes if k==m and x>release]
    neighbor=any(1<=abs(m-p)<=2 and l>=release and (l-release)*ms<=60 and
                 any(r>=u and (r-release)*ms<=240 for r,_ in returns)for l,u,p in upper)if notes else False
    ornaments=bass and not mixed and bool(returns)and neighbor and (first-a)*ms<=70 and (release-first)*ms>=65
    return dict(strict=strict,bass=bass,mixed=mixed,neighbor=neighbor,
                onsetMs=elapsed(first-a),firstMs=elapsed(release-first),pitch=m,
                returnMs=elapsed(returns[0][0]-a)if returns else None,ornament=ornaments)

def audit(v):
    result={}
    for arm in ('312','stop','internal','repeat'):
        total=Counter()
        detail=[]
        for job in read(v,arm):
            p=job['result']
            if 'refusal'in p:
                total['refused']+=1
                continue
            for t in p['targets']:
                r=third(t,p['hands'])
                assert r['bass']==t['attacked']and r['mixed']==t['wrong']
                assert not r['mixed'] and r['strict']==t['early']
                total.update(dict(arrivals=1,snapshot=r['strict'],returning=r['ornament'],
                      returningOutsideSnapshot=r['ornament']and not r['strict'],
                      missing=not (r['strict']or r['ornament'])))
                if not r['strict']:
                    detail.append(dict(seed=job['seed'],slot=t['i'],degree=job['degree'],**r))
        result[arm]=dict(log=pan.sha(path(v,arm).read_bytes()),total=total,detail=detail)
    return result

def adversarial():
    t=dict(join=1000,end=2000,ring=1000,root=43,degree=4)
    def play(a=1010,b=1100,c=1120,d=1250,x=71,y=72,z=71,bass=True):
        q=[(a,b,x,2),(c,1240,y,2),(d,1800,z,2),(1000,1700,62,2),(1012,1820,67,2)]
        if bass:q.append((1000,1980,43,0))
        return third(t,[dict(tick=l,end=u,pitch=p,track=h)for l,u,p,h in q])
    pos=play()
    assert pos['ornament']and not pos['strict']
    assert play(x=70,z=70)['mixed']
    for change in [dict(bass=False),dict(a=1072,b=1140,c=1155),dict(b=1020),
                   dict(x=70),dict(z=83),dict(y=76),dict(c=1180),dict(d=1490),
                   dict(x=74,y=76,z=74)]:
        assert not play(**change)['ornament'],change
    minor=dict(t,degree=3)
    t.update(minor)
    assert play(x=70,y=72,z=70)['ornament']and not play(x=70,y=71,z=70)['ornament']

if __name__=='__main__':
    adversarial()
    for v in sys.argv[1:]:
        a=audit(v)
        print(v,{k:(r['total']['snapshot'],r['total']['returningOutsideSnapshot'],r['total']['missing'])for k,r in a.items()})
        (D.parent/('round'+v)/'sound83.json').write_text(json.dumps(a,indent=1)+'\n')
