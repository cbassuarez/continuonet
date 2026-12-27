"""Compare inversions using the released fingers, then play the entire passage."""
from math import log
from types import SimpleNamespace
from r129 import entrance129
from r029.contact import contact29
from r022.movement import movement22
import voices

def wait(previous,grip):
    # A short, simultaneous placement is only a price estimate. In particular
    # it doesn't predict the actual timing of a moving finger or the next grip.
    keys=sorted(set(grip))
    rows=[dict(tick=0,end=180,pitch=m,track=2,hand='R',finger=i+1)for i,m in enumerate(keys)]
    test=dict(tempo=[(0,contact29.MS)],rows=rows,cut=180)
    result=contact29._hand(previous,test,'R',200,shortest=True)
    return result[0]if result else 201

def motions(e,first,old,prior,exact,posterior):
    layers,edges,_=e.graph
    last=prior['last']
    before=last['posture'] or tuple(last['grip'])
    rates=posterior(prior,dict(b=first.b,d=first.d,accent=abs(first.beat)<1e-6,pcs=first.pcs))
    next_index=layers[3].index(old[3])
    def distance(u,v):return sum(abs(m-n)for m,n in zip(u,v,strict=True))
    for a,u in enumerate(layers[0]):
        if not exact(prior,first,u):continue
        best=None
        for b,v in enumerate(layers[1]):
            if edges[0][a,b]<=0:continue
            for c,w in enumerate(layers[2]):
                if edges[1][b,c]<=0 or edges[2][c,next_index]<=0:continue
                path=[u,v,w]+old[3:]
                cp=voices.audit(e.sl,path)
                if cp['parallels']or cp['unprepared']or any(r[-1]is None for r in cp['required_motion']):continue
                if any(v[r] not in u for i,j,_,_,r in cp['required_motion'] if i==1 and j==2):continue
                cost=distance(v,old[1])+distance(w,old[2])+.4*(distance(u,v)+distance(v,w))
                if best is None or cost<best[0]:best=cost,path
        if best is None:continue
        delay=wait(prior['physical'],u)
        proposal=movement22.classify(before,sorted(set(u)),delay*1000)
        motion=-log(max(.001,rates.get(proposal,1.)))
        price=best[0]+distance(u,tuple(last['grip']))+motion+delay/4
        yield price,best[1],delay,proposal

class Choice:
    def __init__(self,index,failed):
        self.index=index
        self.failed=failed
        self.size=0
        self.log=None
    def apply(self,player,prior,protect,exact,posterior):
        e=player.env
        first=e.sl[0]
        if len(e.sl)<4 or not entrance129.motion(e.sl[1],e.sl[2]):
            raise ValueError('No written entrance into a suspension')
        ranked=sorted(row for row in motions(e,first,e.path,prior,exact,posterior)
                      if tuple(row[1][0])not in self.failed)
        self.size=len(ranked)
        if self.index>=self.size:raise ValueError('No further entrance position')
        _,path,estimate,proposal=ranked[self.index]
        enter,leave,carry,cp=protect(e.sl,path)
        if cp['unprepared']or cp['parallels']or any(r[-1]is None for r in cp['required_motion']):
            raise ValueError('Invalid alternate voicing')
        enter[0].update(m for j,m in prior['owed'])
        e.path,e.enter,e.leave,e.carry,e.cp=path,enter,leave,carry,cp
        self.log=dict(index=self.index,available=self.size,grip=list(path[0]),
                      estimate=estimate,proposal=proposal,avoided=sorted(map(list,self.failed)))

def trials(prior_choices,prior,first,keep,failed):
    yield from prior_choices
    if not prior or not failed:return
    slots=first['structure']
    if len(slots)<4 or (keep is not None and slots[2]['event']>=keep):return
    if not entrance129.motion(SimpleNamespace(**slots[1]),SimpleNamespace(**slots[2])):return
    excluded=frozenset(failed)
    for i in range(3):
        choice=Choice(i,excluded)
        for mode in ('near','thin'):
            yield mode,False,False,choice,None
            if choice.size<=i:return
        if choice.size<=i+1:return
