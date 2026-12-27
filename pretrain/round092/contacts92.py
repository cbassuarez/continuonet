"""Anonymous short-return timing in the existing, licensed ACoRD alignments.

The original streams and per-event observations are read only in memory.
Measure other attacks in a fixed window, independent of the outcome.
"""
from bisect import bisect_left,bisect_right
from collections import Counter,defaultdict
from pathlib import Path
from statistics import median
import sys,json,math
D=Path(__file__).resolve().parent
PRE=D.parent
sys.path.insert(0,str(PRE/'round059/contacts'))
import observations
from observations import read,digest
assert digest(Path(observations.__file__))=='6837cfe4249e1f3c25fd5f5ba25bc210fa004419d9050c0945391c885502a0c3'

def linked(a,b):
    x,t,u=a;y,s,v=b
    return (0<abs(x-y)<=2 and 35000<=s-t<=340000 and min(u-t,v-s)>=14000
        and -min(78000,.85*(s-t))<=s-u<=min(105000,.65*(s-t)))

def short(notes):
    pair=defaultdict(list)
    for i,(m,t,u)in enumerate(notes):
        if m<48:continue
        for delta in (-2,-1,1,2):
            if m+delta>=48:pair[tuple(sorted((m,m+delta)))].append(i)
    options=[]
    for (lo,hi),ids in pair.items():
        for j in range(len(ids)-2):
            i,b,c=ids[j:j+3]
            x,y,z=notes[i],notes[b],notes[c]
            if not linked(x,y) or not linked(y,z)or x[0]!=z[0]:continue
            if z[1]-x[1]<82000 or z[1]-x[2]<8000:continue
            if j>0 and linked(notes[ids[j-1]],x):continue
            if j+3<len(ids)and linked(z,notes[ids[j+3]]):continue
            if any(lo<=m<=hi for k,(m,t,u)in enumerate(notes[i+1:c],i+1)if k!=b):continue
            if hi-lo==2 and any(m==lo+1 and t<z[1]+20000 and u>x[1]-20000
                   for m,t,u in notes[max(0,i-12):c+8]):continue
            options.append((i,b,c))
    used=set()
    for seq in sorted(options):
        if not used.intersection(seq):
            used.update(seq);yield seq

def samples(parts,workset,win=110000):
    out=[]
    for tag,score,cells,notes in parts:
        if tag[0]not in workset:continue
        times=[t for m,t,u in notes]
        openings=sorted((round(r['on']*1e6),round(r['end']*1e6),i)for i,r in cells.items())
        if not openings:continue
        starts=[a for a,b,i in openings];last=None
        for i,b,c in short(notes):
            m,t,u=notes[i];n,s,v=notes[b];_,l,e=notes[c]
            h=bisect_right(starts,t+18000)-1
            if h<0:continue
            a,stop,k=openings[h]
            if l>=stop or t>=stop or min(m,n)<=score[k]['b']:continue
            # This context is confined to the already chosen supporting grip.
            support=[(p,q-t)for j,(p,q,g)in enumerate(notes[bisect_left(times,t-win):bisect_right(times,t+win)],
                     bisect_left(times,t-win))if j not in(i,b,c)and p>=48 and p>score[k]['b']and p not in (m,n)]
            same=[k for k in support if abs(k[1])<=22000]
            later=[k for k in support if k[1]>22000]
            before=[k for k in support if k[1]<-22000]
            kind='spread'if later else'block'if same else'prior'if before else'alone'
            skew=max([q for _,q in later]+[0])/1000
            previous=last[1]if last and t-last[0]<8000000 else None
            gap=(s-t)/1000;back=(l-s)/1000
            row=dict(tag=tag,kind=kind,support=len(support),anyHigher=any(p>m for p,_ in support),
                gap=gap,back=back,total=gap+back,other=skew,clear=gap-skew,direction=int(n>m),
                whole=int(abs(n-m)==2),onset=(t-a)/1000,previous=previous,span=(stop-a)/1000,
                register=m,early=int(t-a<=175000))
            out.append(row)
            last=(l,(gap+back)/2)
    return out

def describe(rows):
    def stat(k):return round(median(r[k]for r in rows),2)if rows else None
    return dict(n=len(rows),musicians=len(set(r['tag'][1]for r in rows)),takes=len(set(r['tag']for r in rows)),
        works=sorted(Counter(r['tag'][0]for r in rows).items()),firstMs=stat('gap'),secondMs=stat('back'),
        totalMs=stat('total'),otherMs=stat('other'),clearMs=stat('clear'),
        clearanceLT50=sum(r['clear']<50 for r in rows))
def report(rows):
    groups=defaultdict(list)
    for r in rows:
        for k in ['all',r['kind']]+(['opening',r['kind']+'Opening']if r['early']else[]):
            groups[k].append(r)
    return {k:describe(v)for k,v in sorted(groups.items())}

def record():
    parts=read()
    return dict(plan=digest(D/'PLAN.md'),source=digest(Path(__file__)),alignment=observations.PINS['local/work/aligned.json'],
        fitPool={str(w):report(samples(parts,{1,2,3},w*1000))for w in (80,110,140)})
if __name__=='__main__':
    x=record()
    (D/'contacts.json').write_text(json.dumps(x,indent=1)+'\n')
    for name,row in x['fitPool']['110'].items():
        print(name,*[row[k]for k in ('n','musicians','firstMs','secondMs','clearMs','clearanceLT50')])
