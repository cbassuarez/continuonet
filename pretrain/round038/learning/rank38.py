"""Probability of an adjacent-finger witness. The native guards still decide eligibility."""
from functools import lru_cache
from pathlib import Path
import json
import math

BLACK=(1,3,6,8,10)
PLAIN=('third','up','step','black','host_black','other_distance','width','lead','return')
FEATURES=PLAIN+('outside','occupied','available','transfer','cross','edge','thumb','near_stretch',
                'distant_stretch','outer','max_gap','fingers_inside')

def features(assignments,t,z,role,direction,proposed):
    """No calls into the solver. Read only the original host and concurrent support assignments."""
    (a,_,m),(x,y,k),(_,b,r)=proposed
    if role not in (3,5) or direction not in (-1,1) or r!=m or (k-m)*direction not in (1,2):
        raise ValueError('Expected one principal and signed neighboring key')
    candidates=[n for n in assignments if n['track']==2 and n['tick']<y and n['end']>x]
    host,=[n for n in candidates if n['pitch']==m and n['tick']==a and n['end']==b]
    target=host['finger']+direction
    active=[]
    for n in candidates:
        if n is host:continue
        move=n.get('transfer')
        if not move:
            active.append((n['pitch'],n['finger']))
        else:
            if x<move['end']:active.append((n['pitch'],move['fingers'][0]))
            if y>move['start']:active.append((n['pitch'],move['fingers'][1]))
    pitches=[v for v,_ in active]+[k]
    outside=not 1<=target<=5
    busy=any(f==target for v,f in active)
    free=not outside and not busy and 'transfer' not in host
    span=[(abs(v-k),abs(f-target),min(f,target)) for v,f in active]
    return dict(third=int(role==3),up=int(direction>0),step=abs(k-m)-1,
                black=int(k%12 in BLACK),host_black=int(m%12 in BLACK),
                other_distance=min((abs(v-k) for v,f in active),default=0)/6,
                width=(max(pitches)-min(pitches))/12,lead=(x-t)/(z-t),**{'return':(b-y)/(z-t)},
                outside=int(outside),occupied=int(busy),available=int(free),transfer=int('transfer' in host),
                cross=int(any((k-v)*(target-f)<0 for v,f in active)),
                edge=int(target in (1,5)),thumb=int(target==1),
                near_stretch=max([0]+[d-3 for d,n,j in span if n==1 and j>1])/3,
                distant_stretch=max([0]+[d-2*n-2 for d,n,j in span if n>=2 and j>1])/4,
                outer=int(any(j==1 for d,n,j in span)),
                max_gap=max([0]+[n for d,n,j in span])/4,
                fingers_inside=sum(1 for d,n,j in span if n==1))

@lru_cache(None)
def load():
    return json.loads(Path(__file__).with_name('rank38.json').read_bytes())

def score(x,quantized=True):
    model=load()
    weights=model['signed'] if quantized else model['float']
    scale=model['scale'] if quantized else 1.
    logit=model['bias']+scale*math.fsum(v*x[k] for k,v in zip(FEATURES,weights,strict=True))
    return 1/(1+math.exp(-max(-35,min(35,logit))))

def predict(p,g,role,direction,proposed,*,quantized=True):
    return score(features(p['fingering']['assignments'],g.t,g.z,role,direction,proposed),quantized)
