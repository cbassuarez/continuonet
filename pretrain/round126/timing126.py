"""A limited timing vote. Never let the meter network add or drop an attack."""
from math import log
from random import Random
from types import SimpleNamespace
from r110 import prefix110 as core
from .touch126 import supported,breath

def projected(contacts,groups):
    """Current grip as it would sound, including staggered lifts."""
    attacks={m:a for m,(a,b,on,j)in contacts.items()}
    notes=[]
    for row in groups:
        for tick,m,gap in row:
            notes.append((attacks[m],tick-gap,m))
            attacks[m]=tick
    notes.extend((a,contacts[m][1],m)for m,a in attacks.items())
    return notes

def forecast(p,contacts,groups,x,sig,period,w):
    # Contacts from the current grip replace their held counterparts once.
    held={(a,m)for m,(a,b,on,j)in contacts.items()if j is None}
    prior=[n for n in p.kb.notes if n['hand']=='R'and n['a']<x and (n['a'],n['m'])not in held]
    prior.extend(dict(hand='R',a=a,u=min(x,b),m=m)
                 for a,b,m in projected(contacts,groups)if a<x)
    proxy=SimpleNamespace(a=x,env=p.env,tempo15=p.tempo15,kb=SimpleNamespace(notes=prior))
    return core.forecast(proxy,sig,period,w)

def prefer(probs,y,z,seconds,jitter):
    """Bound the influence of the earlier rhythm fit on an expressive placement."""
    gain=log(max(float(probs[z]),1.e-7)/max(float(probs[y]),1.e-7))
    return min(gain,1.2)-.22-2.45*seconds-jitter

def place(p,i,contacts,groups):
    sig=p.env.tag['time_signature']
    dim=core.size(sig)
    if not groups or not dim or core._context.get()is None:return groups,[]
    period,w=dim
    phase=round(960*p.env.sl[0].beat)
    start=p.a+(-phase-p.a)%w
    kb=p.kb
    history=[]
    groups=groups[:]
    for x in range(start,p.b-w+1,w):
        if x==p.a and (i==0 or p.env.sl[i-1].b!=p.env.sl[i].b):continue
        # One lower contact continuing or repeated. No second attack in the pulse.
        # Preserve the complete group and each lift on its own side of both cuts.
        eligible=[k for k,g in enumerate(groups)if x<=min(t-gap for t,m,gap in g)and g[-1][0]<x+w]
        if not eligible:continue
        rng=Random(f'place/{p.env.seed}/{i}/{x}')
        def rhythm(gs):return core.pulse.hear(projected(contacts,gs),x,w,.060*w/kb.sec(w))[0]
        y=rhythm(groups)
        if y<2:continue
        options=[]
        for k in eligible:
            group=groups[k]
            for sign in (-1,1):
                for fraction in (.082,.176):
                    delay=sign*kb.ticks(min(.171,kb.sec(w)*fraction)*rng.uniform(.79,1.08))
                    shifted=[(a+delay,m,gap)for a,m,gap in group]
                    if min(t-gap for t,m,gap in shifted)<x or shifted[-1][0]>=x+w:continue
                    trial=groups[:];trial[k]=shifted
                    z=rhythm(trial)
                    if y==z or z<2:continue
                    if not supported(p,i,contacts,trial,breath(p,i)):continue
                    options.append((k,z,delay,shifted,rng.uniform(.0,.70)))
        if not options:continue
        probs,length,old=forecast(p,contacts,groups,x,sig,period,w)
        score=0.;new=y;offset=0;choice=None
        for k,z,delay,shifted,jitter in options:
            weight=prefer(probs,y,z,abs(kb.sec(delay)),jitter)
            if weight>score:
                score=weight;new=z;offset=delay;choice=(k,shifted)
        if choice is not None:
            k,shifted=choice
            groups[k]=shifted
        mass=max(1.e-7,float(sum(probs[2:11])))
        history.append(dict(start=x,width=w,history=length,carried=old,was=y,now=new,offset=offset,
            before=round(float(probs[y])/mass,6),after=round(float(probs[new])/mass,6)))
    return groups,history
