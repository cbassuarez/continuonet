"""Upper silence at a bass change. Use only notes observed before the horizon."""
from functools import lru_cache
from math import exp,log
from pathlib import Path
import json

from r022.movement import movement22 as move

SCORE=len(move.SCORE)
GRIP=SCORE+len(move.GRIP)
RECENT=GRIP+4
LIVE=('count','height','width','shared','latest','oldest','activity','tight_attacks','travel')
NAMES={'score':SCORE,'grip':GRIP,'recent':RECENT,'occupied':RECENT+len(LIVE)}


def inputs(x,prior,cut,prior_bass,pcs,notes):
    """All times are microseconds. All observations stop just before cut−75 ms."""
    if x is None or not 240000<=cut-prior<=4000000:
        return None
    horizon=cut-75000
    v=[(p,a,b) for p,a,b in notes if p>prior_bass and a<horizon]
    active=[(p,a) for p,a,b in v if b>=horizon]
    if not active or len(active)>5:
        return None
    lo,hi=min(m for m,a in active),max(m for m,a in active)
    if hi-lo>16 or len({m for m,a in active})!=len(active):
        return None
    recent=[a for _,a,_ in v if a>=prior-75000]
    prev=x[:GRIP]
    for k in (GRIP,GRIP+len(move.FEEDBACK)):
        prev=[*prev,x[k],x[k+3]]
    return [*prev,len(active),(lo+hi)*.5,hi-lo,sum(m%12 in pcs for m,a in active),
            log((horizon-max(a for p,a,b in v))/1e6+.03),
            log((horizon-min(a for p,a in active))/1e6+.03),
            len(recent),sum(a>=horizon-180000 for a in recent),abs((lo+hi)*.5-x[SCORE])]


def probability(model,values):
    z=model['bias']
    for x,mu,sd,w in zip(values[:len(model['w'])],model['mu'],model['sd'],model['w'],strict=True):
        z+=w*max(-4.,min(4.,(x-mu)/sd))
    return 1/(1+exp(-z))


@lru_cache(1)
def weights():
    return json.loads(Path(__file__).with_name('weights.json').read_bytes())


def from_player(p,event):
    """Consume only past tempo marks, previous upper strikes and current written score."""
    import keyaudit
    if not 1<=event<len(p['bass']):
        return
    _,x,_,_,_=list(move.from_player(p,stop_before=event))[-1]
    tempo=[(round(p['bass'][i][1]*960),p['trajectory'][i]['mpb']) for i in range(event)]
    clock=keyaudit.clock(tempo)
    def time(q):
        return round(clock(round(960*q))/960)
    pitch,t,*_=p['bass'][event-1]
    slots=next(s for s in p['structure'] if s['event']==event)
    cut=time(p['bass'][event][1])
    notes=[(a['m'],time(a['on']),min(cut,time(a['end']))) for a in p['actions']
           if a['hand']=='R' and a['on']<p['bass'][event][1]]
    return inputs(x,time(t),cut,pitch,set(slots['pcs']),notes)


def predict(p,event):
    x=from_player(p,event)
    return {name:probability(model,x) for name,model in weights().items()} if x else None
