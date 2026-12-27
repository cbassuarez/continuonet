"""Compare existing rhythmic choices for the same voice, beginning and destination."""
from math import log
from r083 import intent83
from . import prefix110 as prefix,pulse98 as pulse

def grouping(p,w,events,c):
    start=p.a
    x=[a for a,b,m,h,k,r in events if h=='R'and m!=c['m']]
    if not c['previously']:x.append(c['a'])
    x.extend(c['attack'][1:])
    groups=[];first=None
    for a in sorted(x):
        if not start<=a<start+w:continue
        if first is None or p.kb.sec(a-first)>.060:
            groups.append(min(11,round((a-start)*12/w)))
            first=a
    return pulse.rhythm(groups,True)

def preserve(a,c):
    return (a['rank']==c['rank'] and a['m']==c['m'] and a['bind']==c['bind'] and
        a['keys'][-1]==c['keys'][-1] and a['previously']==c['previously'])

def compare(forecast,choices,chosen,k,draw):
    # Keep both the original samples and their learned priors. Only the
    # difference in support between the two played groupings can move a vote.
    top=0.;pick=chosen
    for j,y,toll in choices:
        gain=.88*log((.026+float(forecast[y]))/(.026+float(forecast[k])))
        score=min(1.48,gain)-toll+float(draw[j]-draw[chosen])
        if score>top:
            pick=j;top=score
    return pick

def choice(p,i,idx,cands,proposed):
    if prefix._context.get() is None:return idx
    draw=getattr(p,'pending110',None)
    if draw is None or len(draw)!=len(cands) or int(draw.argmax())!=idx:return idx
    s=p.env.sl[i];logrow=p.log[-1]
    if (i in p.kb.cad.starts or i in p.kb.cad.land or s.part or p.env.carry[i] or
            i in p.meter_mask or i in p.hide_rhythm or not p.depth or
            logrow.get('prior') or intent83.prior(i) or getattr(s,'sixth19',None)):return idx
    sig=p.env.tag.get('time_signature')
    dim=prefix.size(sig)
    if not dim:return idx
    period,w=dim
    if p.a%w or p.b-p.a<w:return idx
    current=cands[idx]
    k=grouping(p,w,proposed,current)
    other=[]
    for j,c in enumerate(cands):
        if j==idx or draw[j]<=draw[idx]-1.48 or not preserve(current,c):continue
        y=grouping(p,w,proposed,c)
        if y==k:continue
        if c['keys']==current['keys']:toll=0.
        elif c['source']['family']==current['source']['family']:toll=.18
        else:toll=.40
        toll+=.17*abs(len(c['keys'])-len(current['keys']))
        if draw[j]+1.48>draw[idx]+toll:other.append((j,y,toll))
    if not other:return idx
    probs,length,old=prefix.forecast(p,sig,period,w)
    pick=compare(probs,other,idx,k,draw)
    target=grouping(p,w,proposed,cands[pick])
    logrow['meter110']=dict(start=p.a,width=w,history=length,carried=old,was=k,now=target,
        original=current['keys'],before=round(float(probs[k]),5),after=round(float(probs[target]),5))
    return pick

def perform(p,i,idx,cands,events,pinned):
    if not pinned:
        pick=choice(p,i,idx,cands,events)
        if pick!=idx:
            if p.perform_choice(i,cands[pick],events):return True
            # No writes to the keybed precede the final physical acceptance.
            row=p.log[-1]
            row['meter110']['withdrawn']=row.pop('rejection','refused')
    return p.perform_choice(i,cands[idx],events)
