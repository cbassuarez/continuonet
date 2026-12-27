"""Only anonymized tallies and fitted coefficients leave memory."""
from pathlib import Path
from collections import Counter,defaultdict
from bisect import bisect_right
from math import log2
import sys,json
import numpy as np
D=Path(__file__).resolve().parent
sys.path[:0]=[str(D),str(D.parent/'round059/contacts')]
import decay116 as decay
import observations as source
from observations import us,outcome

def collect():
    parts=source.read()
    mapped,env=decay.measure()
    assert json.loads(json.dumps(mapped))==json.loads((D/'decay.json').read_bytes())
    check,_=source.extract(parts,160000)
    legacy={(s['tag'],s['site'],s['x'][11]):s['y']for s in check}
    assert len(legacy)==8819
    joins=[];people=sorted({t for (w,t,n),_,_,_ in parts})
    coverage=defaultdict(Counter)
    for tag,seq,cells,notes in parts:
        times=[x[1]for x in notes]
        w,player,take=tag
        for i,r in sorted(cells.items()):
            h=cells.get(i+1);kind='step' if r['bass_motion']else 'pedal'
            sample=coverage[kind]
            sample['pairs']+=1
            if not h or r['multi'] or h['multi']:continue
            t=us(h['on'])
            x=t-150000
            elapsed=x-us(r['on'])
            if elapsed<50000 or us(h['end'])-t<200000:continue
            sample['unbroken']+=1
            old,new=seq[i:i+2]
            a,b=old['parts'][0],new['parts'][0]
            A=({old['b']%12}|set(a['tones']))
            B=({new['b']%12}|set(b['tones']))
            high=max(48,old['b']+3,new['b']+3)
            index=bisect_right(times,x)
            kept,live=source.visible(notes[:index],high,x)
            recent=sum(-350000<z<=0 for _,z,_ in kept)
            future=[(m,z)for m,z,end in notes[index:bisect_right(times,t+160000)] if m>=high]
            keys=[]
            for k,when in sorted(live.items()):
                if k%12 not in A&B or len(when)!=1 or when[0]>-20000:continue
                age=-when[0]
                end,=[e-t for m,z,e in notes[:index]if m==k and z==x-age and e>x]
                onset=[z-t for m,z in future if m==k]
                y=outcome(onset,end)
                if kind=='step':assert y==legacy.pop((tag,i+1,k))
                if k not in env:
                    sample['outside']+=1
                    continue
                timescale=mapped['keys'][k]
                keys.append(dict(age=age/1e6,k=k,y=y,level=decay.level(env,k,age/1e6),
                    q20=timescale['last20']/1000,q30=timescale['last30']/1000,q40=timescale['last40']/1000,
                    root=(k-new['b'])%12==0,oldroot=(k-old['b'])%12==0,must=k%12 in b['required'],
                    third=(k-new['b'])%12 in (3,4),top=k==max(live),holding=age>elapsed,
                    cluster=any(z!=k and abs(a+age)<=32000 for z,a,_ in kept),
                    clearance=(onset[0]-end)/1e6 if onset else None,attack=onset[0]/1e6 if onset else None))
            if not keys:continue
            isnew=any(m not in {k['k']for k in keys} for m,z in future)
            joins.append(dict(work=w,person=people.index(player),take=take,site=i+1,elapsed=elapsed/1e6,
                old=r['written'],new=h['written'],move=r['bass_motion'],foot=h['downbeat'],pulse=h['pulse'],
                size=len(live),recent=recent,common=len(A&B),repeat=A==B,manual=r['source']!='auto',
                keys=keys,other=isnew,kind='moving' if kind=='step' else ('same' if A==B else 'change')))
    assert not legacy
    return joins,dict(coverage)

def describe(rows):
    keys=[k for row in rows for k in row['keys']]
    sites={(q['work'],q['site'])for q in rows}
    target=lambda j:[k['y'] for k in j['keys']]
    retakes=[r for r in rows if 0 in target(r)]
    def count(pred):return sum(bool(pred(r))for r in rows)
    def survey(vals):
        return np.quantile(vals,[0,.1,.5,.9,1]).round(4).tolist()if vals else []
    return dict(joins=len(rows),keys=len(keys),sites=len(sites),works=len({a for a,b in sites}),
        renewed=sum(k['y']==0 for k in keys),held=sum(k['y']==1 for k in keys),released=sum(k['y']==2 for k in keys),
        retakes=len(retakes),freshOnly=count(lambda r:0 not in target(r)and r['other']),
        someHeld=count(lambda r:1 in target(r)and 0 in target(r)),
        allCarried=count(lambda r:set(target(r))=={1} and not r['other']),
        choice=count(lambda r:0 in target(r)and len(set(target(r)))>1),
        age=survey([k['age']for k in keys]),spacing=survey([r['elapsed']+.15 for r in rows]),
        gap=survey([k['clearance']for k in keys if k['y']==0]),onset=survey([k['attack']for k in keys if k['y']==0]))

def inventory():
    joins,coverage=collect()
    out=dict(pins=source.PINS,total=coverage,groups={})
    for name,rows in [('all',joins)]+[(n,[j for j in joins if j['kind']==n])for n in ('moving','same','change')]:
        q=out['groups'][name]=dict(summary=describe(rows),
            subsets={str(w):describe([v for v in rows if v['work']==w])for w in range(1,6)})
        for key,limit in (('age',1.),('age',2.),('age',3.),('age',4.),('level',20),('level',30),('level',40)):
            def old(k):return k['age']>=limit if key=='age' else -k['level']>=limit
            q[key+str(limit)]=describe([v for v in rows if any(old(k) for k in v['keys'])])
        print(name,q['summary'],flush=True)
    decay.save(D/'contacts.json',out)
if __name__=='__main__':inventory()
