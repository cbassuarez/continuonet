"""Shape a spare voice before hand commitment. Share measured pulse evidence across dances."""
from contextvars import ContextVar
from functools import lru_cache,wraps
from itertools import combinations
from math import log,isfinite
from pathlib import Path
import json
import numpy as np
import grips04
from r050 import style50
from r083 import intent83
from r110 import prefix110
from keybed import MS

_context=ContextVar('dance119',default=None)
# Relative artistic preferences for group, single voice, paired answers,
# and a late answer. These values are playing directions, not fitted effects.
COLOR={'chaconne':(1.45,.08,.46,-.70),
       'passacaille':(-1.50,.70,.98,.35),
       'sicilienne':(-1.25,.50,-.15,1.40)}

def invite(read):
    @wraps(read)
    def call(*args,**kw):
        state=None
        if prefix110._context.get()is not None and kw.get('ending')is None:
            name=style50.canonical(kw.get('style','unspecified'))
            f=kw.get('florid',1)
            if name in COLOR and type(f)in (int,float)and isfinite(f)and 0<f<=1:
                state=(name,float(f))
        token=_context.set(state)
        try:return read(*args,**kw)
        finally:_context.reset(token)
    return call

@lru_cache(maxsize=1)
def tables():
    return json.loads(Path(__file__).with_name('pulse118.json').read_bytes())

def measure(notes,x,w,spread):
    """Same categories as the written study, with a first-key reference for each spread."""
    groups=[]
    for a,u,m in sorted(notes):
        if not x<=a<x+w:continue
        if not groups or a-groups[-1][0]>spread:groups.append((a,set()))
        groups[-1][1].add(m)
    if not groups:return 0,0
    first,keys=groups[0]
    held=any(a<first<u for a,u,m in notes)
    contact=3 if len(keys)>1 else 2 if held else 1
    if first-x>spread:return contact,2
    if len(groups)==1:return contact,1
    if len(groups)>2:return contact,5
    return contact,3+int(3*(groups[1][0]-x)>=2*w)

def previous(p,sig,w):
    if p.a>=w:
        x=p.a-w
        # Recent keys retain absolute performance time through a tempo change.
        ns=[n for n in p.kb.notes if n['hand']=='R'and n['u']>x and n['a']<p.a]
        from keyaudit import clock
        times=clock(p.tempo15)
        first,stop=times(x),times(p.a)
        return measure([(n['onset'],n['off'],n['m'])for n in ns],first,stop-first,60*MS)
    prior=prefix110._context.get()or{}
    if (p.a==0 and prior.get('meter')==list(sig) and prior.get('words')and
            prior.get('phase',0)==round(960*p.env.sl[0].beat)):
        # R110 stores chord/overlap anywhere inside a pulse. Only a single
        # group gives the exact first contact. Otherwise back off for that head.
        y,held,chord,retake,overlap,tail=prefix110.decode(prior['words'][-1])[1]
        rhythm=(0,0,2,1,3,3,4,5,5,5,5)[y]
        return (0 if not rhythm else (3 if chord else 2 if overlap else 1)if y==3 else -1),rhythm
    return -1,-1

def support(meter,j,hist,result):
    values=[]
    for task,s,k in zip(('contact','rhythm'),hist,result,strict=True):
        row=tables()[meter][task][j][s+1]
        values.append(log(.032+row[k]/sum(row)))
    return .56*values[0]+.44*values[1]

def evaluation(p,w,period,j,events,prior,edits=()):
    cut={(a,m):out for m,a,out,t,u in edits if a<p.a}
    notes=[(n['a'],cut.get((n['a'],n['m']),n['u']),n['m'])for n in p.held if n['u']>p.a]
    notes.extend((a,u,m)for a,u,m,h,k,z in events if h=='R')
    head='3/4'if period==3 else '6/8'
    hist=prior
    score=0.
    observed=[]
    for t in range(p.a,p.b-w+1,w):
        heard=measure(notes,t,w,p.kb.ticks(.06))
        score+=support(head,j%(3 if period==3 else 2),hist,heard)
        hist=heard
        observed.append(heard)
        j+=1
    return score,observed

def place(p,i):
    state=_context.get()
    if not state or p is None or not p.kb.cad:return
    e=p.env;kb=p.kb;s=e.sl[i]
    sig=e.tag.get('time_signature')
    name,f=state
    if tuple(sig or ())not in (((6,8),(12,8))if name=='sicilienne'else((3,4),(3,2))):return
    period,w=prefix110.size(sig)
    cur=p.log[-1]
    if (p.b-p.a<w or round(960*s.beat)%w or i+1>=len(e.sl) or i in p.omit
            or s.part or s.role not in ('_','53','6') or e.score[s.event]['multi']
            or i in kb.cad.starts or i in kb.cad.land or e.carry[i]
            or cur.get('prior')or cur.get('simplified')or cur.get('open_passage')or intent83.prior(i)
            or any(key in cur for key in ('inside107','flow54','close07','clausula09','landing63','grip04','mr04','return70'))
            or getattr(s,'to_end',False)or getattr(s,'sixth19',None)
            or getattr(s,'hemi',0) or p.hold_bass_run(i)):return
    j=round(960*s.beat)//w
    return name,f,sig,period,w,j


def anchors(p,i,events):
    """Additional live fingers that can rise again after the start of the slot."""
    if not i:return {}
    e=p.env
    if e.sl[i-1].part or e.sl[i-1].cycle!=e.sl[i].cycle or e.sl[i-1].b==e.sl[i].b:return {}
    if i-1 in p.kb.cad.starts or i-1 in p.kb.cad.land:return {}
    if e.carry[i-1] or e.leave[i-1] or e.enter[i-1]:return {}
    from r034 import commit34
    limit=commit34.promises(p.log)
    busy={m for a,b,m,h,k,z in events}
    if any(k in p.log[-2]for k in ('flow54','inside107','clausula09','return70','grip04','open_passage')):return {}
    return {n['m']:n for n in p.held if n['a']<p.a and n['m']not in busy
        and n['u']>=p.a+p.kb.ticks(.37)and n['m'] in e.path[i-1] and
        n['kind']in ('place','spread','response119')and limit.get((n['a'],n['m']),0)<=p.a}

def offers(p,i,events,w,period,holds):
    """Let a subset speak again, leaving the other part and all old promises in place."""
    kb=p.kb;e=p.env
    sticky=e.enter[i]|e.carry[i]|e.leave[i]|e.carry[i+1]
    placed={m:j for j,(a,u,m,h,kind,must)in enumerate(events)if h=='R'and
        kind in ('place','spread')and m in e.path[i]and m not in sticky
        and 0<=a-p.a<=kb.ticks(.165)and kb.sec(u-a)>=.43}
    placed.update({m:None for m in holds if m in e.path[i]and m not in sticky})
    if not placed:return
    pressed=[(a,u,m)for a,u,m,h,_,_ in events if h=='R']
    pressed.extend((n['a'],n['u'],n['m'])for n in p.held if n['u']>p.a)
    if len({m for a,b,m in pressed})<2:return
    steps=(p.b-p.a)//w
    # The meter belongs to these accompanying entries only.
    if period==3:
        offsets=[w,2*w]if steps>=2 else []
        offsets+=[w//2,w+w//2]
    else:offsets=[2*w//3,w+2*w//3,w,2*w+2*w//3]
    pool={}
    for d in offsets:
        t=p.a+d
        if kb.sec(p.b-t)<.145:continue
        if any(a!=t and kb.sec(abs(t-a))<.132 for a,u,m in pressed):continue
        allowed={m for m,j in placed.items() if kb.sec((events[j][1] if j is not None else holds[m]['u'])-t)>=.123 and
            kb.sec(t-(events[j][0] if j is not None else p.a))>=.270}
        # A later contact may be part of a running voice. Leave it alone.
        if any(a<t<u and m not in e.path[i]for a,u,m in pressed):continue
        if allowed:pool[d]=sorted(allowed)
    for d,keys in pool.items():
        for width in (1,2):
            for group in combinations(keys,width):
                if not any(a<p.a+d-kb.ticks(.11) and u>p.a+d+kb.ticks(.067)
                           and m not in group for a,u,m in pressed):continue
                yield placed,tuple((m,d)for m in group)
    for d1,d2 in combinations(sorted(pool),2):
        if d2-d1>w:continue
        if period!=3 and (d1%w!=2*w//3 or d2%w!=2*w//3):continue
        if any(p.a+d1<a<p.a+d2 for a,u,m in pressed):continue
        for m in pool[d1]:
            for n in pool[d2]:
                if m==n:continue
                if not any(a<p.a+d1-kb.ticks(.11)and u>p.a+d2+kb.ticks(.067)
                           and k not in (m,n) for a,u,k in pressed):continue
                yield placed,((m,d1),(n,d2))

def apply(p,i,events,placed,keys,name,holds):
    # A new stroke follows a real lift. Do not create a second voice by
    # overlapping two recordings of a single physical key.
    gap={'chaconne':.107,'passacaille':.069,'sicilienne':.081}[name]
    trial=events.copy()
    edits=[]
    for m,d in keys:
        q=placed[m]
        if q is None:
            n=holds[m]
            a,u,h=n['a'],n['u'],'R'
        else:a,u,_,h,k,must=events[q]
        t=p.a+d
        out=min(t-p.kb.ticks(gap),u)
        if q is not None:trial[q]=(a,out,m,h,k,must)
        trial.append((t,u,m,h,'response119',True))
        edits.append([m,a,out,t,u])
    return trial,edits

def play(p,i,events):
    where=place(p,i)
    if not where:return events
    name,f,sig,period,w,j=where
    holds=anchors(p,i,events)
    plans=list(offers(p,i,events,w,period,holds))
    if not plans:return events
    e=p.env;slot=e.sl[i]
    hist=previous(p,sig,w)
    old,before=evaluation(p,w,period,j,events,hist)
    bar=(p.a+round(e.sl[0].beat*960))//(period*w)
    section=np.random.default_rng([e.seed,11900,bar//2])
    pressure=float(section.uniform(-.68,.68))
    high=bool(section.integers(2))
    draw=np.random.default_rng([e.seed,11901,i])
    chord,solo,chain,late=COLOR[name]
    stay=float(draw.gumbel())
    played=[r['dance119']for r in p.log[-4:-1]if 'dance119'in r]
    options=[]
    count={}
    for indices,seq in plans:
        group=len(seq)>1 and seq[0][1]==seq[-1][1]
        family='group' if group else 'answer' if len(seq)>1 else 'solo'
        off=bool(seq[0][1]%w)
        count[family,off]=1+count.get((family,off),0)
        score=(chord if group else chain if len(seq)>1 else solo)
        score+=late*off
        if name=='chaconne':score+=.68*(not off)-.65*off+.65*group
        if name=='sicilienne':score+=.44*off-2.6*(not off)-1.46*group
        if name=='passacaille':score+=.44*(seq[-1][0]<max(e.path[i]))-.84*group
        score+=.33*((seq[0][0]==max(e.path[i]))==high)
        if played:
            score-=.41*(played[-1]['keys'][0][0]==seq[0][0])+.43*len(played)
            score+=.16*(played[-1]['family']==family)
        trial,edits=apply(p,i,events,indices,seq,name,holds)
        value,after=evaluation(p,w,period,j,trial,hist,edits)
        gain=max(-1.6,min(1.6,value-old))
        score+=.83*gain+pressure+float(draw.gumbel())
        options.append((score,trial,edits,family,off,after,gain))
    best=[]
    for score,trial,edits,family,off,after,gain in options:
        net=score-log(count[family,off])-stay-1.08+.38*f
        if net>0:best.append((net,trial,edits,family,after,gain))
    for net,trial,edits,family,after,gain in sorted(best,key=lambda a:-a[0]):
        changed=[]
        accepted=False
        try:
            for m,a,out,t,u in edits:
                if a>=p.a:continue
                n=holds[m]
                changed.append((n,n['u'],n['off']))
                n.update(u=out,off=p.kb.abs(out))
            accepted=grips04.feasible(p,i,trial)
        finally:
            if not accepted:
                for n,u,off in changed:n.update(u=u,off=off)
        if not accepted:continue
        p.log[-1]['dance119']=dict(name=name,phase=j,width=w,history=hist,before=before,
            after=after,family=family,keys=edits,gain=round(gain,6),margin=round(net,6))
        return trial
    return events

def anticipate(p,i,stops,next_bass,line):
    """Offer to free or carry one common finger while this grip is still a proposal."""
    where=place(p,i)
    if not where or line:return
    name,f,sig,period,w,j=where
    e=p.env;k=p.kb;s=e.sl[i];z=e.sl[i+1]
    if ((p.b-p.a)%w or k.sec(p.b-p.a)<.47 or z.part or z.b==s.b
        or i+1 in k.cad.starts or i+1 in k.cad.land or z.role not in ('_','53','6')
        or i+1 in p.omit or i+2>=len(e.sl) or getattr(z,'hemi',0)
        or getattr(z,'sixth19',None)or getattr(z,'to_end',False)):return
    fixed=(e.enter[i]|e.leave[i]|e.carry[i]|e.enter[i+1]|e.leave[i+1]|e.carry[i+1]|
           {n['m']for n in p.held if n['u']>=p.a})
    shared=sorted((set(stops)&set(e.path[i+1]))-fixed-set(next_bass))
    if not shared:return
    d=p.b-p.a
    prev=previous(p,sig,w)
    meter='3/4'if period==3 else '6/8'
    # Forecast a continuing stroke versus a separate chord at the *next*
    # pulse. Marginalize intervening contact classes, never the proposed future notes.
    hist={prev[0]:1.}
    for r in range(d//w+1):
        P=tables()[meter]['contact'][(j+r)%(3 if period==3 else 2)]
        hist={l:sum(prob*P[old+1][l]/sum(P[old+1])for old,prob in hist.items())for l in range(4)}
    reattack=hist[3]+.40*hist[1]
    ring=hist[0]+hist[2]+.60*hist[1]
    q=.9*log((.06+reattack)/(.06+ring))
    # A phrase may broaden into a fuller returning stroke, or keep the
    # upper key singing while the free voices go on to their next grip.
    bias={'chaconne':1.56,'passacaille':-1.42,'sicilienne':-.58}[name]
    rng=np.random.default_rng([e.seed,i,11902])
    shared.sort(reverse=name!='chaconne')
    for m in shared:
        old=stops[m]
        prefer=(1. if old<d else -1.)*.60
        accent=bool(round(z.beat*960)==w)
        score=q+bias+prefer+(.42 if accent and name=='chaconne'else 0.)
        score+=float(rng.logistic())
        if score>0 and old==d:
            new=d-k.ticks(float(rng.uniform(.102,.168)))
        elif score<0 and old<d and k.sec(d-old)>.072:new=d
        else:continue
        if k.sec(new)<.30:continue
        stops[m]=new
        p.log[-1]['touch119']=dict(name=name,key=m,fromEnd=p.a+old,offer=p.a+new,
            edge=p.b,history=prev,renew=round(reattack,6))
        return

def line(p,i,masses,cands):
    """Compare complete existing figures. Free attacks keep their own timing."""
    where=place(p,i)
    if not where or len(cands)<2 or p.log[-1].get('passage113'):return masses
    name,f,sig,period,w,j=where
    prev=previous(p,sig,w)
    meter='3/4'if period==3 else '6/8'
    row=tables()[meter]['rhythm'][j%(3 if period==3 else 2)][1+prev[1]]
    prior=next((q for q in reversed(p.log[-3:-1])if q.get('type')=='diminution'),{})
    area=(p.a+round(p.env.sl[0].beat*960))//(period*w*2)
    answer=(area+p.env.seed)%2
    leads=[]
    for k,c in enumerate(cands):
        if masses[k]<-1e5:continue
        inside=[a-p.a for a in c['attack'][1:]if p.a<a<p.a+w]
        y=1 if not inside else 5 if len(inside)>=2 else 3+int(inside[0]*3>=2*w)
        r=c['rank']
        x=.42*log(.046+row[y]/sum(row))
        if name=='chaconne':
            # Let a figure answer in another voice in the next short phrase.
            x+=.92*(r==(2 if answer else 1))+.66*(y in (1,3))+.37*(not c['bind'])
        elif name=='passacaille':
            x+=.96*c['bind']+.59*(r<2)+.64*(r==prior.get('rank'))+.61*c['previously']
        else:
            x+=1.61*(y==4)+.31*(y==1)-.48*(y==5)
        leads.append(x)
        masses[k]+=x
    if leads and max(leads)-min(leads)>.01:
        p.log[-1]['line119']=dict(name=name,history=prev,span=round(max(leads)-min(leads),6))
    return masses

