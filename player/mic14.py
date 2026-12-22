"""Separate check of the extractor on known key times, under other moving
parts. This small synthetic test supplies no training examples."""
from pathlib import Path
from collections import Counter
import numpy as np,json
import sound14,acord14,trajectories
from instrument import render as r
from sound import room

def candidates(ev):
    scores={(x[0],x[1]):x[2] for x in ev}
    for q in sound14.strong(ev):
        if len(q['keys'])==4 and (q['weight']<.825 or min(scores[t,p] for t,p in zip(q['on'],q['keys']))<.67):continue
        yield q

def render(rows,raw):
    notes=[];target=[];pos=0.
    for q in rows:
        w,p,t,i,indices=q['source']
        a,b=q['on'][0]-.9,q['on'][-1]+.88
        for m,u,d in raw[w,p,t]:
            if a<=u<=b and 36<=m<=84 and d>=.016:notes.append((m,pos+u-a,min(.8,d)))
        target.append([(m-1,pos+y-a) for m,y in zip(q['keys'],q['on'])])
        pos+=b-a+.92
    x=np.zeros((r.frames(pos),2),np.float32)
    for m,t,d in notes:
        u=r.frames(t);z=r.voice('harpsichord',m,r.frames(d));n=min(len(z),len(x)-u)
        x[u:u+n]+=z[:n]
        a=u+r.frames(d);z=r.sample('release',m);n=min(len(z),len(x)-a)
        x[a:a+n]+=.36*z[:n]
    v=room(x)
    args,buf=r.audio(v)
    b=r.ff(*args,'-ar','16000','-ac','1','-f','f32le','-',data=buf)[0]
    ev,shift=sound14.taps(np.frombuffer(b,dtype='<f4'))
    pred=list(candidates(ev));tally=Counter();examples=[]
    for q in pred:
        error=[min([abs(t-a) for p,a,d in notes if p-1==m]+[10.]) for t,m in zip(q['on'],q['keys'])]
        good=sum(v<=.035 for v in error)
        tally.update(predicted=1,whole_chain=int(good==len(error)),attacks=len(error),matched=good)
        examples.append(dict(**q,nearest_seconds=error))
    tally['input_bodies']=len(rows)
    tally['retrieved_four_or_more']=sum(any(sum(any(p==m and abs(t-a)<.035 for t,m in zip(q['on'],q['keys']))for p,a in z)>=4 for q in pred)for z in target)
    return dict(totals=tally,examples=examples)
if __name__=='__main__':
    raw=trajectories.inputs()[-1];data=list(acord14.examples())
    out={}
    for w in [1,2,3,4,5]:
        out[w]=render([q for q in data if q['source'][0]==w],raw)
        print(w,out[w]['totals'],flush=True)
    Path('results/mic14.json').write_text(json.dumps(out,indent=1))
