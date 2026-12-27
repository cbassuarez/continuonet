"""The boundary is an attack on the bass floor. Only previous upper groups are features."""
from itertools import product
from math import log2

def motion(groups,unit):
    """Return run, same-voice run, side change and leap indicators.

    Each group holds its first onset and (pitch, written voice) pairs.
    No attack can be reused to jump over an intervening group.
    """
    line=linked=reverse=wide=0
    for (a,u),(b,v),(c,w)in zip(groups,groups[1:],groups[2:]):
        if b-a>unit or c-b>unit or min(len(u),len(v),len(w))>1:continue
        for (m,x),(p,y),(q,z)in product(u,v,w):
            d=p-m;e=q-p
            if not d or not e:continue
            if max(abs(d),abs(e))<=2:
                if d*e>0:
                    line=1
                    if x==y==z and x is not None:linked=1
                else:reverse=1
            elif d*e>0:wide=1
    return [line,linked,reverse,wide]

def upper(notes,x,end,unit,spread=0):
    groups=[];carried=False
    for t,b,k,v in sorted(notes,key=lambda z:(z[0],z[2])):
        if t<x:
            carried|=b>x
            continue
        if t>=end:break
        if not groups or t-groups[-1][0]>spread:groups.append((t,[]))
        groups[-1][1].append((k,v))
    n=len(groups)
    # Count a simultaneous upper group once, including an occupied key as
    # context but never as a new strike on the new bass.
    return [min(8,n),int(carried),sum(len(g)>1 for a,g in groups)>0,*motion(groups,unit)]

def lower(period,compound,phase,length,prev,nxt):
    """Inputs expressed in local pulses. Pitch motion enters in coarse classes."""
    def move(step):
        return [step is None,step==0,step is not None and abs(step)<=2 and step!=0,
                step is not None and step<0,step is not None and abs(step)in (5,7)]
    return [1.,period==2,period==3,period==4,bool(compound),phase==0,phase==1,
            phase>=period-1,phase%1!=0,length>=period,phase+length>=period,
            min(4,length)/4,max(-3,min(2,log2(length))),length<1,length>=2,
            *move(prev),*move(nxt)]

def features(base,past,mode='long'):
    """Each prior row stores its bass features plus its measured outcome."""
    f=list(base)
    if mode=='bass':return f
    for lag in (1,2,3,4):
        if len(past)<lag:f.extend([0]*8);continue
        old,y=past[-lag]
        n,held,chord,*_=y
        f.extend([1.,old[11],old[12],n/8,n>0,n>=3,held,chord])
    if mode=='density':return f
    def movement(ago):
        return [] if len(past)<ago else past[-ago][1][3:]
    for lag in ([1] if mode=='last' else [1,2,3,4]):
        shape=movement(lag)
        if not shape:f.extend([0]*3);continue
        line,_,turn,wide=shape
        f.extend((line,turn,wide))
    if mode=='long':
        last=[y[3]for _,y in past[-8:]]
        f.extend((sum(last)/max(1,len(last)),sum(last[-2:])==2,
            bool(last and last[-1])and base[5],bool(last and last[-1])and base[14]))
    return f
