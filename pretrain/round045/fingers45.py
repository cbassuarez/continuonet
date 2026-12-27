"""Masked finger prediction on a planned step and return, in pitch order."""
from functools import lru_cache
from pathlib import Path
import itertools,json
import numpy as np
import fingers15

# A turn has an outward and an inward step. Only the principal fingers may coincide.
PATHS=tuple((u,v,w) for u,v,w in itertools.product(range(1,6),repeat=3) if u<v and w<v)
UNIT=960000

def orient(f,up):
    return f if up else 6-f

def displaced(m,n,up):
    return max(-1,min(1, (m-n)*(1 if up else -1)/12))

def contacts(rows,ignore):
    for r in rows:
        if r['track']!=2:continue
        a,b,m=r['tick'],r['end'],r['pitch']
        if (a,b,m) in ignore:continue
        swap=r.get('transfer')
        if swap:
            yield a,swap['end'],m,swap['fingers'][0]
            yield swap['start'],b,m,swap['fingers'][1]
        else:yield a,b,m,r['finger']

def features(notes,rank,grip,time,others):
    (a,al,m),(x,y,n),(b,z,last)=notes
    assert a<al<=x<y<=b<z and last==m and abs(m-n) in (1,2)
    up=m<n
    unit=UNIT*250
    def interval(t,s):return min(2,(time(t)-time(s))/unit)
    black=lambda m:int(m%12 in fingers15.BLACK)
    local=[int(up),black(m),black(n),abs(n-m)-1,(m-64)/24,
           interval(al,a),interval(x,al),interval(y,x),interval(b,y),interval(z,b),
           int(rank==0),int(rank==len(grip)-1),len(grip)/4,
           displaced(min(grip),m,up),displaced(max(grip),m,up)]
    # Rotate the finger axis along with step direction. Every input is an
    # *other* contact. Never expose the removed host or any of its transfers.
    slots=[[] for _ in range(6)]
    A,X,B,Z=map(time,(a,x,b,z))
    for t,u,p,f in others:
        if time(u)<A-2*unit or time(t)>Z+2*unit:continue
        slots[orient(f,up)].append((time(t),time(u),p))
    detail=[]
    for rows in slots[1:]:
        for when,end,pitch in ((A,time(al),m),(X,time(y),n),(B,Z,m)):
            overlap=[p for t,u,p in rows if t<end and u>when]
            detail.extend((int(bool(overlap)),displaced(overlap[0],pitch,up) if overlap else 0))
        before=min(((A-u,p) for t,u,p in rows if u<=A),default=None)
        after=min(((t-Z,p) for t,u,p in rows if t>=Z),default=None)
        for hit in (before,after):
            if hit is None:detail.extend((0,0,0))
            else:detail.extend((1,displaced(hit[1],m,up),hit[0]/unit))
    return local,detail

def unpack(model):
    def weights(k):
        q=np.frombuffer(bytes.fromhex(model[k]),np.int8).reshape(-1,len(model[k+'s']))
        return q.astype(np.float32)*np.asarray(model[k+'s'],np.float32)
    return weights('w'),np.array(model['b'],np.float32),weights('v'),np.array(model['c'],np.float32)

def logits(x,params):
    w,b,v,c=params
    return np.tanh(np.asarray(x,dtype=np.float32)@w+b)@v+c

@lru_cache(maxsize=1)
def model():
    return unpack(json.loads(Path(__file__).with_name('hand45.json').read_bytes()))

def choices(notes,rank,grip,time,other):
    local,context=features(notes,rank,grip,time,other)
    scores=logits(local+context,model())
    up=notes[0][2]<notes[1][2]
    for i in sorted(range(len(scores)),key=lambda j:-scores[j]):
        yield tuple(orient(f,up) for f in PATHS[i])
