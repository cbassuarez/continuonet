"""Anonymous overlap counts inside ongoing grips. Reconcile exactly with the R066 screen."""
from bisect import bisect_left
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
from typing import NamedTuple
import sys,gzip,json
import numpy as np
D=Path(__file__).resolve().parent
P=D.parent
L=P.parent/'local'/D.name
sys.path[:0]=[str(P/'round066/release'),str(P/'round062/contacts')]
from contact66 import check,sha,quant
import collect

class Strike(NamedTuple):
    # interval classes are relative to the moving hand, never an absolute key
    work:int
    player:int
    site:int
    size:int
    a:int
    b:int
    gap:int
    second:int
    entry:int
    index:int
    meter:int
    allChord:int
    start:int
    stop:int
    limit:int
    soon:int
    next:int
    repeated:int
    left:int
    middle:int
    together:int

def events(parts,keep,width,attacks=False):
    who=sorted({p for (w,p,t),*rest in parts})
    assert len(who)==7 and len(parts)==175
    for (w,p,take),score,cells,keys in parts:
        if w not in keep:continue
        on=[x[1]for x in keys]
        for i,c in sorted(cells.items()):
            if c['multi']:continue
            x,y=collect.us(c['on']),collect.us(c['end'])
            low=max(48,c['bass']+3)
            ix=bisect_left(on,x)
            prev=any(m>=low for m,_,_ in keys[bisect_left(on,x-48000):ix])
            live=[z for z in keys[ix:bisect_left(on,y)]if z[0]>=low]
            groups=list(collect.group(live,width*1000))
            valid=[collect.label(g,x,y,prev)in ('one','two','three')for g in groups]
            if attacks:
                # Reapply geometry and placement without dropping short keys.
                valid=[collect.label([(m,t,y)for m,t,_ in g],x,y,prev)in ('one','two','three')for g in groups]
            pcs=set(score[i]['parts'][0]['tones'])|{c['bass']%12}
            def linked(j):
                if j<=0 or j>=len(groups)or not valid[j]or not valid[j-1]:return False
                return 63000<=groups[j][0][1]-groups[j-1][0][1]<=236000
            def horizon(j,prior):
                # Observe the planned next contact only, even if the hand
                # returns again later. These features contain no end times.
                if j+1>=len(groups):return 0,0
                a,b=groups[j],groups[j+1]
                if not 63000<=b[0][1]-a[0][1]<=236000:return 0,0
                return b[0][1]-a[0][1],sum(1<<k for k,m in enumerate(prior)if any(n==m for n,t,u in b))
            k=0
            for j,t in enumerate(groups):
                if not linked(j):
                    k=0;continue
                k+=1
                f=groups[j-1]
                at=t[0][1];first=f[0][1]
                earlier=[m for m,u,v in f]
                now=[m for m,u,v in t]
                pulse=int(c['pulse'])+int(c['downbeat'])
                chord=lambda old:int(all(m in pcs for m in {z%12 for z in old+now}))
                root=lambda notes:int(c['bass']%12 in {m%12 for m in notes})
                overlap=lambda g:min(u for m,v,u in g)-at
                lead=int(j==1 and first<=x+120000)
                if set(earlier).isdisjoint(now):
                    reach=max(earlier+now)-min(earlier+now)
                    delay,reuse=horizon(j,earlier+now)
                    last=max(u for m,v,u in f)-at
                    yield Strike(w,who.index(p),i,2,10*len(f)+len(t),max(now)-max(earlier),
                        at-first,reach,lead,min(k,8),pulse,chord(earlier),root(earlier),root(now),
                        y-at,delay,reuse,0,overlap(f),last,overlap(f+t))
                if not(j>=2 and linked(j-1)and len(groups[j-2])==len(f)==len(t)==1):continue
                (m,u,d),(n,v,e),(q,z,g)=groups[j-2][0],f[0],t[0]
                a,b=n-m,q-n
                if not 0<abs(a)<=9 or not 0<abs(b)<=9:continue
                delay,reuse=horizon(j,[m,n,q])
                compact=m!=q and max(m,n,q)-min(m,n,q)<=12
                lag=min(d,e,g)-z if compact else -10**8
                yield Strike(w,who.index(p),i,3,a,b,v-u,z-v,int(j==2 and u-x<=120000),
                    min(8,j-2),pulse,chord([m,n]),root([m]),root([q]),y-z,delay,reuse,
                    int(m==q),d-z,e-z,lag)
def check_old(rows,width,keep):
    bag=defaultdict(Counter)
    for r in rows:
        if r.size!=3:continue
        y=int(r.together>=32000)if r.together> -10**8 else -1
        rec=[r.a,r.b,round(r.gap/1000,3),round(r.second/1000,3),r.entry,int(r.index>0),
             int(r.middle>=12000),y]
        bag[str(r.work)+'|'+str(r.player)][json.dumps(rec,separators=(',',':'))]+=1
    groups=P/'round066/release/groups.json'
    assert sha(groups)=='0a433728d8ccc47b906e1487c50a372c01815b3dfaebde9c74acf018acc95e47'
    prior=L.parent/f'round066/release/groups{width}.json.gz'
    raw=gzip.decompress(prior.read_bytes())
    assert sha256(raw).hexdigest()==json.loads(groups.read_bytes())['widths'][str(width)]['sha256']
    assert bag=={k:t for k,t in json.loads(raw).items()if int(k.split('|')[0])in keep}

def memberships(r):
    if r.size==2:
        yield 'pairs'
        if r.allChord:yield 'pairs-chord'
        if r.soon:
            yield 'pairs-in'
            if r.allChord:yield 'pairs-in-chord'
            if r.index>1:yield 'pairs-inner'
            if r.index>1 and r.allChord:yield 'pairs-inner-chord'
            if r.a>13:yield 'pairs-multi'
        return
    yield 'triples'
    if r.together==-10**8:return
    yield 'compact'
    shape='rise'if min(r.a,r.b)>0 else 'fall'if max(r.a,r.b)<0 else 'turn'
    wide=min(abs(r.a),abs(r.b))>=3
    prefix=''if not wide else 'wide-'
    for term in (['all',shape,'wide',prefix+shape]if wide else ['all',shape]):
        yield 'triple-'+term
        if r.soon:yield 'moving-'+term
        if r.allChord:yield 'chord-'+term
        if r.allChord and r.soon:
            yield 'both-'+term
            if r.index:yield 'middle-'+term
            if r.next&1:yield 'reset-'+term
            if r.soon>=88000:yield 'room-'+term
        if wide and r.gap+r.second<=240000:yield 'quick-'+term

def counts(rows):
    g=defaultdict(list)
    for r in rows:
        for key in memberships(r):g[key].append(r)
    results={}
    for k,z in sorted(g.items()):
        results[k]=dict(n=len(z),players=len({r.player for r in z}),works=len({r.work for r in z}),
            sites=len({(r.work,r.site)for r in z}),initial=sum(r.entry for r in z),
            inner=sum(r.index>int(r.size==2) for r in z),old12=sum(r.left>=12000 for r in z),
            old32=sum(r.left>=32000 for r in z),recent12=sum(r.middle>=12000 for r in z),
            all32=sum(r.together>=32000 for r in z),immediate=sum(bool(r.soon)for r in z),
            reset=sum((r.next&1)>0 for r in z),oldMs=quant([r.left/1000 for r in z]),
            allMs=quant([r.together/1000 for r in z if r.together!=-10**8]))
    return results

def pins():
    return {k:sha(P/k)for k in ['round159/PLAN.md','round159/observe159.py',
         'round062/contacts/collect.py','round066/release/groups.json','round059/contacts/observations.py']}
def path(arm,width):return L/f'onsets-{arm}-{width}.json.gz'
def read(arm,width=24,attacks=False):
    packet=json.loads(gzip.decompress(path(arm,width).read_bytes()))
    assert packet['pins']==pins()and packet['width']==width and packet['arm']==arm
    return [Strike(*r)for r in packet['unfiltered'if attacks else 'rows']]
def record(arm):
    keep={'fit':[1,2,3],'004':[4],'005':[5]}[arm]
    if arm!='fit':assert (D/'LOCK.md').exists()
    check()
    parts=collect.read()
    report=dict(arm=arm,pins=pins(),widths={})
    L.mkdir(exist_ok=True,parents=True)
    for width in (12,24,36):
        rs=list(events(parts,keep,width))
        check_old(rs,width,keep)
        plain=list(events(parts,keep,width,True))
        body=dict(pins=pins(),width=width,arm=arm,rows=rs,unfiltered=plain)
        pack=path(arm,width)
        raw=gzip.compress(json.dumps(body,sort_keys=True).encode(),mtime=0)
        if pack.exists():assert pack.read_bytes()==raw
        else:pack.write_bytes(raw)
        h=counts(rs)
        report['widths'][str(width)]=dict(sha256=sha(pack),counts=h,unfiltered=counts(plain))
        if width==24:
            for k,z in h.items():
                print(k,z['n'],z['sites'],z['initial'],z['old12'],z['all32'])
    target=D/(arm+'.json')
    if target.exists():assert report==json.loads(target.read_bytes())
    else:target.write_text(json.dumps(report,indent=1,sort_keys=True)+'\n')
if __name__=='__main__':record(sys.argv[1])
