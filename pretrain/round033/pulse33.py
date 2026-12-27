"""A pulse anchored by a new upper attack. No source identifier or future input."""
import math
from functools import lru_cache

ALIASES={'C':'chaconne ciaccona ciacona chacone','P':'passacaglia passacaille passacalio',
         'S':'sicilienne siciliano siciliana siciliene','G':'gigue giga jig'}
PULSES={'3/4':3,'6/8':2,'12/8':4}
def family(sig):
    return {'3/4':'CP','6/8':'SG','12/8':'SG'}.get(sig,'')

def canonical(name,sig):
    name=str(name).strip().lower()
    return next((c for c in family(sig) if name in ALIASES[c].split()),None)

@lru_cache(None)
def vector(sig,j,past,c,kind='full',given=0):
    assert 0<=j<PULSES[sig] and -1<=past<=3 and c in family(sig)
    position=[int(j==k) for k in range(3)]+[int(j==PULSES[sig]-1)]
    recent=[int(past==k) for k in (-1,0,1,2,3)]
    contrast=1 if c in ('C','S') else -1
    x=[1,int(sig=='12/8')]+position
    if given:x+=[int(given==k) for k in (1,2,3)]
    if kind!='meter':x+=recent
    if kind in ('title','full'):x+=[contrast*v for v in [1]+position]
    if kind=='full':x+=[contrast*v for v in recent]
    return tuple(x)

def unpack(head):
    if isinstance(head,dict):
        return [[a]+[scale*x for x in q] for a,scale,q in head['rows']]
    return head

def distribution(x,head):
    logits=[0.]+[math.fsum(a*b for a,b in zip(row,x,strict=True)) for row in unpack(head)]
    top=max(logits)
    scores=[math.exp(v-top) for v in logits]
    return [v/sum(scores) for v in scores]

def predict(model,sig,j,past,c):
    def forecast(given):
        return distribution(vector(sig,j,past,c,model['kind'],given),
                            model['third' if given else 'next'])
    return forecast(0),[0.]+[forecast(v)[1] for v in (1,2,3)]
