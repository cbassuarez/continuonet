"""Measure sounding three-key sweeps and repeated strokes in a delivered passage."""
from pathlib import Path
from collections import Counter,defaultdict
from statistics import median
import sys,json
import numpy as np
D=Path(__file__).resolve().parent
PRE=D.parents[1]
sys.path.insert(0,str(PRE/'round065/hand'))
from capture65 import get,cells,keys as panels,pan,spec
from motion.audit import clock

def measure(r):
    ms=clock(r)
    counts=Counter()
    values=defaultdict(list)
    times=[]
    received=pan.keys(r['rows'])
    right=sorted((a,u,m) for a,u,m,h in received if h==2)
    for s,f in cells(r):
        seq=f['times']
        at=set(seq)
        # Assess all groups and classify only clean, separate three-key opportunities.
        runs=defaultdict(list)
        for a,u,m in right:
            if a in at:runs[a].append((m,u))
        counts['groups']+=len(seq)
        times.extend(seq)
        for j,t in enumerate(seq):
            if j:
                prior=max(u for a,u,m in right if a<t)
                air=ms(prior,t)
                counts['upperLifts24']+=air>=24
                counts['upperLifts50']+=air>=50
                priorEnd=max(u for m,u in runs[seq[j-1]])
                counts['priorOverlap']+=ms(t,priorEnd)>=12
            if j<2 or any(len(runs[x])!=1 for x in seq[j-2:j+1]):continue
            a,b,c=seq[j-2:j+1]
            g1,g2=ms(a,b),ms(b,c)
            if not 63<=min(g1,g2) or max(g1,g2)>236:continue
            (x,d),(y,e),(z,h)=triplet=[runs[v][0]for v in [a,b,c]]
            p=y-x;q=z-y
            if max(abs(p),abs(q))>9 or p*q==0:continue
            counts['singleTriples']+=1
            if p*q<=0:
                counts['reversal']+=1
                counts['shortTurn']+=ms(c,e)<12
                continue
            if not abs(p+q)<=12:continue
            overlap=ms(c,min(d,e,h))
            name='rise'if p>0 else'fall'
            labels=[name]
            if g1+g2<=240:
                labels.append(name+'240')
                if min(abs(p),abs(q))>=3:
                    labels.append('skips'+name)
                    if j<len(seq)-3:labels.append('inside'+name)
            for tag in labels:
                counts[tag]+=1
                counts[tag+'32']+=overlap>=32
                values[tag].append(overlap)
            if p>0:
                returnTime=min([ms(c,k)for k in seq[j+1:]if any(m in (x,y,z)for m,u in runs[k])]+[1.e4])
                counts['room']+=returnTime>=88
                counts['far']+=returnTime>=176
                counts['classes']+=len(set(v%12 for v in [x,y,z]))==3
        notes=[(a,u,m)for a,u,m in right if a in at]
        for k in range(len(notes)-5):
            def grip(z):
                samples=notes[z:z+3]
                (a,d,x),(b,e,y),(c,h,z)=samples
                ks=frozenset((x,y,z))
                if len(ks)!=3 or max(ks)-min(ks)>12 or ms(a,c)>240 or ms(c,min(d,e,h))<32:return
                direct=0
                if ms(a,c)>=48 and min(ms(a,b),ms(b,c))>=8:
                    direct=1 if x<y<z else -1 if x>y>z else 0
                return a,max(d,e,h),direct,ks
            pair=grip(k);back=grip(k+3)
            if not pair or not back or pair[-1]!=back[-1]:continue
            counts['double']+=1
            if not 210<=ms(pair[0],back[0])<=520 or ms(pair[1],back[0])<50:continue
            counts['clearDouble']+=1
            if pair[2]*back[2]==-1:counts['alternate']+=1
    return counts,values
def aggregate(rows):
    stats=Counter();allv=defaultdict(list)
    for r in rows:
        if not r['trace'].get('roll'):continue
        stats['rolls']+=1
        c,v=measure(r)
        stats.update(c)
        for k,items in v.items():allv[k].extend(items)
    def dist(v):
        return [round(float(q),3)for q in np.percentile(v,[0,10,25,50,75,90,100])]
    return dict(counts=stats,overlapMs={k:dist(v)for k,v in allv.items()})
if __name__=='__main__':
    cases={k:aggregate(get('065',k))for k in panels}
    allx=aggregate(r for k in panels for r in get('065',k))
    print(allx['counts'])
    print(allx['overlapMs']['rise'])
    (D/'before.json').write_text(json.dumps(dict(archive=spec('065')['after_sha256'],panels=cases,total=allx),indent=1)+'\n')
