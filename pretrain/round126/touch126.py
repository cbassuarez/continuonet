"""Renew an existing chord with free fingers. Times are seconds until projection."""
from math import log
from random import Random
from keybed import MS
from r121 import phrase121

def breath(p,i):
    """Room before the hand travels into an approaching close."""
    end=.30
    if i in p.kb.cad.starts and p.env.sl[i].d>=2*p.env.meter:end+=.94
    return p.b-p.kb.ticks(end)

def recent(p):
    # Simultaneous notes have no pitch order. A real block breaks a circuit.
    groups=[]
    for note in p.kb.notes[-24:]:
        if note['hand']!='R':continue
        tick=note['a']
        if groups and tick==groups[-1][0]:groups[-1][1].append(note['m'])
        else:groups.append((tick,[note['m']]))
    keys=[]
    for _,row in sorted(groups):
        if len(row)>1:keys=[]
        else:keys.extend(row)
    return keys[-8:]

def repeated(keys,m):
    """Cost of extending the last figure by another turn or circuit."""
    if not keys:return 0.
    if m==keys[-1]:return 1.40
    price=0.
    if len(keys)>=2 and m==keys[-2]:price=.30
    if len(keys)>=3 and keys[-3:-1]==[keys[-1],m]:price+=1.6
    if len(keys)>=4 and keys[-4:-2]==[keys[-1],m]:price+=.46
    if len(keys)>=5 and keys[-5:-2]==keys[-2:]+[m]:price+=4.0
    if len(keys)>=7 and keys[-7:-3]==keys[-3:]+[m]:price+=2.4
    return price

def supported(p,i,contacts,groups,stop):
    """The whole time a group lifts, at least one other key stays down."""
    kb=p.kb
    last={m:t[2]for m,t in contacts.items()}
    end=None
    for group in groups:
        first=min(t-g for t,m,g in group)
        finish=group[-1][0]
        if end is not None and kb.sec(first-end)<.120:return False
        if finish>=stop or first<=p.a:return False
        moving={m for _,m,_ in group}
        if len(moving)!=len(group):return False
        if not any(m not in moving and last[m]<=kb.abs(first) and b>finish
                   for m,(_,b,_,_)in contacts.items()):return False
        for t,m,g in group:
            if (kb.abs(t)-last[m]<405*MS or kb.sec(t-p.a)<.165 or
                kb.sec(contacts[m][1]-t)<.224 or
                (m in p.env.enter[i]and kb.sec(t-p.a)<.52)):return False
            last[m]=kb.abs(t)
        end=finish
    return True

def play(p,i,contacts,free,life,amount,continuation):
    """Build a series of small groups. Include the real keyboard clock at the join."""
    kb=p.kb
    seed=p.env.seed
    s=p.env.sl[i]
    rng=Random(f'restrike/{seed}/{i}')
    clock=Random(f'breath/{seed}/{i}')
    keys=recent(p)
    latest={m:contacts[m][2]for m in contacts}
    fresh=sorted((a,m)for m,(a,b,on,j)in contacts.items()if j is not None)
    if len(fresh)>1 and fresh[0][0]==fresh[-1][0]:keys=[]
    else:keys.extend(m for _,m in fresh)
    prior=phrase121.earlier(p,i,continuation)
    former=[]if not prior else prior[1]
    visited=[]
    groups=[]
    stop=breath(p,i)
    pace=.56+1.99*(1-amount)**1.6
    def left(t):
        return max(min(kb.sec(b-t),life[m]/1000-(kb.abs(t)-latest[m])/(1000*MS))
                   for m,(_,b,_,_)in contacts.items()if m in life)
    def draw(t,avoid=()):
        possible=[]
        for m in free:
            if m in avoid or kb.sec(contacts[m][1]-t)<.24:continue
            if m in p.env.enter[i]and kb.sec(t-p.a)<.52:continue
            age=(kb.abs(t)-latest[m])/MS
            if age<max(450,life[m]*(.36-.20*amount)):continue
            # Rising urgency with a ceiling. The driest key should not always win.
            need=min(2.,age/life[m])
            score=log(.16+need)+.16*(m%12==s.degrees.get(3))
            score+=rng.uniform(-.92,.92)-repeated(keys,m)
            possible.append((m,score))
        if not possible:return
        k=max(possible,key=lambda item:item[1])[0]
        # Compare the same hand on its last return, allowing for expressive time.
        def old(m):
            return any(n==m and abs(kb.sec(t-p.a-u))<.214 for u,n in former)
        if len(possible)>1 and old(k):
            q=max(possible,key=lambda item:item[1]-.94*old(item[0]))[0]
            if q!=k:visited.append((t,k,q))
            return q
        return k
    duration=kb.sec(p.b-p.a)
    remaining=left(p.a)
    # A carried grip may be practically dry. Do not repeatedly restart the same
    # little movement at the bar line. A fresh attack can stand on its own.
    first=min(duration*(.59-.36*amount),pace*clock.uniform(.76,1.26))
    first=min(first,max(.21,remaining*clock.uniform(.63,.90)))
    if not fresh:first=min(first,clock.uniform(.19,.71)*pace)
    t=p.a+kb.ticks(max(.185,first))
    previous=0.
    while t<stop:
        m=draw(t)
        size=0
        if m is not None:
            def strike(at,n):return (at,n,kb.ticks(clock.uniform(.072,.130)))
            group=[strike(t,m)]
            if len(contacts)>2 and len(free)>1 and clock.random()<.13+.40*amount:
                spread=clock.choices([0.,clock.uniform(.036,.087),clock.uniform(.111,.204)],
                                      [.34,.40,.26])[0]
                u=t+kb.ticks(spread)
                if u<stop:
                    n=draw(u,(m,))
                    if n is not None:group.append(strike(u,n))
            # When a supporting finger would be missing, try a single return.
            while group and not supported(p,i,contacts,groups+[group],stop):group.pop()
            if group:
                groups.append(group)
                size=group[-1][0]-t
                for u,n,g in group:latest[n]=kb.abs(u)
                if len(group)>1 and not size:keys=[]
                else:keys=(keys+[n for u,n,g in group])[-8:]
        # Some answers follow quickly and some have a breath. Never shorten a
        # group just to hit a division of the bar.
        space=pace*clock.uniform(.59,1.49)
        if abs(previous-space)<.12*pace:space*=.78 if previous>pace else 1.22
        space=min(space,max(.48,left(t+size)*clock.uniform(.75,.95)))
        previous=max(.32,kb.sec(size)+.30,space)
        t+=max(1,kb.ticks(previous))
    return groups,visited
