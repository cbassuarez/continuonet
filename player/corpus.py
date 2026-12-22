"""Canonical, time-aligned bass events and upper intervals. Time in quarters."""
import json,math,re
from pathlib import Path
from legacy.score import scores
import numpy as np
KEY={1:'F',2:'B',3:'G',4:'Dm',5:'Bm'}
SIG={1:-1,2:5,3:1,4:0,5:2} # the Marcello score has no flats in the signature
NAT=[0,2,4,5,7,9,11]
LET='CDEFGAB'
ALTER={'flat':-1,'natural':0,'sharp':1,'double-sharp':2,'double-flat':-2,'flat-flat':-2}
def accident(l,k):
    return int(k>0 and l in 'FCGDAEB'[:k])-int(k<0 and l in 'BEADGCF'[:-k])
def interval(e,n,modifier=''):
    if n in (1,8) and not modifier:return e['b']%12
    j=(LET.index(e['n'][0])+n-1)%7
    val=NAT[j]+ALTER.get(modifier,accident(LET[j],e['sig']))
    if modifier in ('backslash','cross') and (val-e['b'])%12!={4:6,6:9}.get(n,-1):val+=1
    if modifier=='slash' and n==5:val=e['b']+6
    return val%12

def part(e,raw,d,off,carry=False):
    nums={n for n,a in raw}
    a=dict(raw)
    if 9 in nums: roles=[3,5,9]; f='9'
    elif 7 in nums:roles=[3,5,7];f='7'
    elif 2 in nums or 4 in nums and a.get(4) in ('sharp','backslash','cross') and 3 not in nums:roles=[2,4,6];f='42'
    elif 4 in nums and 3 in nums:roles=[3,4,6];f='43'
    elif 6 in nums and 4 in nums:roles=[1,4,6];f='64'
    elif 6 in nums and 5 in nums or a.get(5)=='slash':roles=[3,5,6];f='65'
    elif 6 in nums or carry:roles=[1,3,6];f='6'
    elif 4 in nums:roles=[1,4,5];f='4'
    else:roles=[1,3,5];f='53'
    tones=[interval(e,n,a.get(n,a.get(10,'') if n==3 else '')) for n in roles]
    specified=sorted({interval(e,n,mod) for n,mod in raw if n in (2,3,4,5,6,7,8,9,10)})
    return dict(tones=tones,role=roles,fam=f,required=specified,d=d,off=off,explicit=bool(raw))
def prepare(seq,sig):
    for i,e in enumerate(seq):
        prev=seq[i-1] if i and abs(seq[i-1]['on']+seq[i-1]['d']-e['on'])<.0001 else None
        nex=seq[i+1] if i+1<len(seq) and abs(e['on']+e['d']-seq[i+1]['on'])<.0001 else None
        e.update(sig=sig,di=e['b']-prev['b'] if prev else None,do=nex['b']-e['b'] if nex else None,name=e['n'])
        ff=e['figs'] or [([],e['d'])]
        carry=not e['figs'] and prev and e['n'][0]==prev['n'][0] and e['di']==-1 and prev['parts'][-1]['fam']=='6'
        missing=sum(1 for _,d in ff if d==0)
        diff=e['d']-sum(d for _,d in ff)
        fallback=missing and diff<=0 or not missing and abs(diff)>.001
        off=0;ps=[]
        for raw,d in ff:
            dt=e['d']/len(ff) if fallback else (d or diff/missing)
            p=part(e,raw,dt,off,carry)
            ps.append(p);off+=dt
        e.update(parts=ps,fig='x' if e['figs'] else '',family=ps[0]['fam'] if e['figs'] else '_',
                 multi=int(len(ps)>1),alter=int(any(a for raw,_ in ff for _,a in raw)))
    return seq
def from_text(line,sig=0,meter=4):
    t=down=0;seq=[]
    for word in line.replace('|',' | ').split():
        if word=='|':down=t;continue
        x=re.fullmatch(r'([A-G])([#b]?)([234])(?::([#bn2-9/\-]+))?(?:\*([0-9.]+))?',word)
        if not x:raise ValueError(word)
        l,a,o,ff,ds=x.groups();d=float(ds or 1)
        b=12*(int(o)+1)+NAT[LET.index(l)]+{'b':-1,'':0,'#':1}[a]
        if d<=0 or not 36<=b<=64:raise ValueError(word)
        figs=[]
        for f in ff.split('-') if ff else []:
            bits=re.findall(r'([#bn]?)([2-9])',f.replace('/',''))
            if not bits or ''.join(a+n for a,n in bits)!=f.replace('/',''):raise ValueError(word)
            figs.append(([(int(n),{'#':'sharp','b':'flat','n':'natural','':''}[a]) for a,n in bits],0))
        seq.append(dict(id=len(seq),b=b,n=l+a+o,d=d,on=t,accent=int((t-down)%meter==0),figs=figs));t+=d
    if not seq:raise ValueError('empty bass')
    return prepare(seq,sig)
def get_scores():
    return {k:prepare(seq,SIG[k]) for k,seq in scores().items()}
def observed(take,seq):
    """Use performed bass anchors for the local clock. Keep sustained notes in the labels."""
    g=take['groups']
    assert [q['id'] for q in g]==[e['id'] for e in seq]
    seen=set();out=[]
    for i,(q,e) in enumerate(zip(g,seq)):
        start=q['t'];end=g[i+1]['t'] if i+1<len(g) else None
        prev=seen.copy()
        seen.update((p,t) for p,t,d in q['notes'])
        if start is None or end is None or not .115<end-start<5 or e['do'] is None or not any(p==e['b'] and abs(t-start)<1e-4 for p,t,d in q['notes']):
            out.append(None);continue
        notes=[]
        for p,t,d in sorted(q['notes'],key=lambda n:n[1]):
            if p<=e['b'] or p>91 or d<.018:continue
            rel=(t-start)/(end-start);stop=rel+d/(end-start)
            if rel>=1 or stop<=0:continue
            notes.append([p,round(rel,5),round(stop,5),int((p,t) in prev or t<start-.1)])
        out.append(notes)
    return out
def load():
    S=get_scores()
    T=json.loads(Path('aligned.json').read_text())
    for r in T:
        r['obs']=observed(r,S[r['piece']])
        del r['groups']
    return S,T
def slots(seq):
    for i,e in enumerate(seq):
        for j,p in enumerate(e['parts']):
            yield i,j,e,p
def active(notes,t):
    return {m for m,a,b,*_ in notes if a<=t<b}
def occupancy(notes,p):
    y=np.zeros(12)
    for t in (.125,.375,.625,.875):
        for pc in {m%12 for m in active(notes,(p['off']+p['d']*t))}:y[pc]+=.25
    return y
if __name__=='__main__':
    S,T=load()
    for k,s in S.items():
        print(k,len(s),sum(len(e['parts']) for e in s),sum(x is not None for r in T if r['piece']==k for x in r['obs']))
