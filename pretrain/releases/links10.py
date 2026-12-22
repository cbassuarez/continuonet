"""Infer successive keys from onset groups without inspecting the measured lift."""
from lab10 import *
import sys
from bisect import bisect_left
from itertools import pairwise
from collections import Counter
import touch25 as model
def bundles(take):
    groups=[]
    for x,y,m in take:
        if not groups or x-groups[-1][0][0]>56000:groups.append([])
        groups[-1].append((x,y,m))
    return groups
def routes(g,h):
    """Retain a stable rank or an unambiguous nearest neighbor. Exclude repetitions."""
    a=sorted(k for _,_,k in g);b=sorted(k for _,_,k in h)
    if len(a)!=len(set(a))or len(b)!=len(set(b)):return []
    def near(m,pitches):
        best=min(abs(m-n)for n in pitches)
        return [n for n in pitches if abs(n-m)==best]
    out=[]
    for x,y,m in g:
        for z,u,n in h:
            if m in b or n in a or not model.link(m,n,z-x):continue
            if abs(m-n)>5:continue
            if len(a)==len(b)and a.index(m)==b.index(n):
                # With several keys, reject an apparent rank jump chosen over
                # a clearly closer alternative in either direction.
                if len(a)>1 and (n not in near(m,b) and m not in near(n,a)):continue
            elif near(m,b)!=[n] or near(n,a)!=[m] or abs(n-m)>2:continue
            out.append(((x,y,m),(z,u,n)))
    cc=Counter(k for pair in out for k in pair)
    return [(a,b)for a,b in out if cc[a]==cc[b]==1]
def extract(split):
    import trajectories as tr
    seqs,takes,raw=tr.inputs()
    assert digest(Path.cwd()/'acord.zip')=='4cb6efca4bb28b596aa97934e41084909b1fd7bb43e2caa0c11f1e9e04dbfe8c'
    works={'train':{1,2,3},'dev':{4},'test':{5}}[split]
    stats=Counter();data=[];source=Counter();loc=set()
    for r in takes:
        w,p,t=r['piece'],r['player'],r['take']
        if w not in works:continue
        stats['takes']+=1
        seq=seqs[w];gs=r['groups'];notes=raw[w,p,t]
        seen={(m,a)for m,a,d in notes}
        anchors=[(s['b'],g['t'])if (s['b'],g['t'])in seen else None for s,g in zip(seq,gs)]
        skip=set(anchors)
        attacks=sorted((int(round(a*1.e6)),int(round((a+d)*1.e6)),int(m))for m,a,d in notes if (m,a)not in skip and d>0)
        times=[a for a,u,m in attacks]
        valid={}
        for i,s in enumerate(seq[:-1]):
            if not(anchors[i]and anchors[i+1]and s['do']is not None and len(s['parts'])==1):continue
            lo,hi=(int(round(1.e6*anchors[j][1]))for j in (i,i+1))
            if not 165000<hi-lo<5000000:continue
            valid[i]=(lo,hi,{m%12 for m in s['parts'][0]['tones']})
        # Put attacks synchronized with a bass on its side of the cut.
        # Anticipations are not evidence for this task.
        groups=bundles(attacks)
        ix={n:j for j,n in enumerate(attacks)}
        index={n:i for i,(lo,hi,pcs)in valid.items()for n in attacks[bisect_left(times,lo):bisect_left(times,hi)]}
        hops=[routes(g,h)for g,h in pairwise(groups)]
        for j,edges in enumerate(hops):
            prior={n:m for m,n in hops[j-1]} if j else {}
            after={m:n for m,n in hops[j+1]} if j+1<len(hops)else {}
            for a,b in edges:
                i=index.get(a);end=index.get(b)
                if i is None or end not in (i,i+1):continue
                x,y,m=a;z,u,n=b
                if m<=seq[i]['b'] or n<=seq[end]['b']:continue
                lo,hi,pcs=valid[i];across=int(i!=end)
                if across and z-hi>min(160000,.36*(valid[end][1]-hi)):continue
                prev=prior.get(a)if index.get(prior.get(a))==i else None
                nxt=after.get(b)if index.get(after.get(b))==end else None
                run=bool(prev or nxt)
                # Two different chord members on one bass can be an ascending
                # or descending roll. Demand an actual step in the local path.
                mobile=bool(abs(m-n)<=2 or prev and abs(prev[2]-m)<=2 or nxt and abs(nxt[2]-n)<=2)
                if not across and (not mobile or not run):
                    stats['possible roll']+=1;continue
                if across and (len(groups[j])==len(groups[j+1])==1 and not run and abs(m-n)>2):continue
                history=model.completed(attacks[bisect_left(times,lo-model.HORIZON):bisect_left(times,lo)],lo)
                assert all(h[0]<lo for h in history)
                e=model.event(m,n,z-x,seq[i]['b'],pcs,prev[2] if prev else None)
                if across:e['boundary']=True
                item=dict(id=[w,p,t,i,ix[a]],slot=lo,on=x,event=e,history=history,across=bool(across),run=run,
                          # end of the key relative to following strike, in microseconds
                          after=z-y,length=y-x,shape=[len(groups[j]),len(groups[j+1])],
                          y=min(1.,(y-x)/(z-x)))
                data.append(item);loc.add((w,i));source[p]+=1
                for kind in ('all','across' if across else 'inside'):
                    stats[kind]+=1
                    stats[kind+' long overlap']+=int(y-z>100000)
                    stats[kind+' short and gap']+=int(y-x<90000 and z-y>100000)
                    stats[kind+' release before next']+=int(y<z)
    stats['locations']=len(loc)
    print(split,dict(stats),dict(source))
    write('data/path-'+split+'.json.gz',data)
    write('data/path-'+split+'-stats.json',dict(counts=stats,players=source))
if __name__=='__main__':
    for part in sys.argv[1:]:extract(part)
