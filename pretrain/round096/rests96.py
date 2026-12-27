"""Describe releases of the 164 returns, classified after the fact by actual overlap."""
from bisect import bisect_right
from collections import Counter
from pathlib import Path
import sys,json,numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'round092'))
from contacts92 import read,digest,short
def rows(parts):
    for tag,score,cells,notes in parts:
        if tag[0]not in (1,2,3):continue
        openings=sorted((round(r['on']*1e6),round(r['end']*1e6),i)for i,r in cells.items())
        starts=[a for a,b,i in openings]
        for i,b,c in short(notes):
            m,t,u=notes[i];n,s,v=notes[b];_,l,e=notes[c]
            h=bisect_right(starts,t+18000)-1
            if h<0:continue
            a,stop,k=openings[h]
            if l>=stop or t>=stop or min(m,n)<=score[k]['b']:continue
            other=[(p,q,w)for p,q,w in notes[:b]if p>=48 and p>score[k]['b'] and
                p not in (m,n)and q<s and w>s]
            long=sum(q<t and w>l for p,q,w in other)
            link=sum(t+22000<q<s and w>l for p,q,w in other)
            yield dict(n=len(other),held=long,spread=link,ms=(s-u)/1000,work=tag[0],
                       player=tag[1],take=tag,fraction=(s-u)/(s-t))
def group(z):
    def quartiles(key):
        return np.round(np.quantile([r[key]for r in z],[.1,.25,.5,.75,.9,.95]),4).tolist()if z else[]
    return dict(n=len(z),works=len(set(r['work']for r in z)),players=len(set(r['player']for r in z)),
        takes=len(set(r['take']for r in z)),gapMs=quartiles('ms'),gapPart=quartiles('fraction'),
        overlap=sum(r['ms']<=0 for r in z),atLeast50=sum(r['ms']>=50 for r in z))
def report():
    data=list(rows(read()))
    assert len(data)==164
    return dict(plan=digest(D/'PLAN.md'),base=digest(D.parent/'round092/contacts92.py'),
        method=digest(Path(__file__)),whole=group(data),alone=group([r for r in data if not r['n']]),
        one=group([r for r in data if r['n']==1]),many=group([r for r in data if r['n']>1]),
        double=group([r for r in data if r['held']and r['spread']]))
if __name__=='__main__':
    result=report()
    (D/'releases.json').write_text(json.dumps(result,indent=1)+'\n')
    for k,v in result.items():
        if type(v)==dict:print(k,v['n'],v['players'],v['gapMs'],v['gapPart'],v['overlap'],v['atLeast50'])
