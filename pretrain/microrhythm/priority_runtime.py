"""Private MR05 player. Only the ornament entry and register decisions can change.

Configure once per dedicated process. No future played contact enters the
comparison. Players with a live reader lack a fixed harmonic path and abstain.
"""
from fractions import Fraction
from functools import lru_cache
from math import tanh
from statistics import mean

import priority

enabled = False
style = 'unspecified'
trace = None
weights = lru_cache(1)(priority.load)


def signature(env):
    pair = env.tag.get('time_signature')
    if pair:
        return f'{pair[0]}/{pair[1]}'
    quarters = Fraction(str(env.meter)).limit_denominator(32)
    return f'{quarters.numerator}/{4*quarters.denominator}'


def protected(env,i,m):
    return any(m in table.get(i,()) for table in (env.enter,env.carry,env.leave))


def site(env,i,r):
    """Role describes a planned register, not measured fingering or voice identity."""
    seq,path = env.sl,env.path
    s = seq[i]
    host = path[i][r]
    a,b = (seq[i-1] if i else None), (seq[i+1] if i+1<len(seq) else None)
    before = path[i-1][r] if a else None
    after = path[i+1][r] if b else None
    return priority.describe(host=host,bass=s.b,duration=s.d,
        signature=signature(env),beat=s.beat,style=style,
        before=before,after=after,prev_bass=a.b if a else None,next_bass=b.b if b else None,
        fig=(s.text,),attack=not protected(env,i,host),
        opening=i==0,ending=b is None,arrival=b is None and bool(a),
        close=i+2==len(seq),bass_motion=bool(a and a.b!=s.b),
        bridge=bool(b and host in env.carry.get(i+1,())),
        preparation=bool(b and host in env.carry.get(i+1,())),
        resolving=bool(a and host in env.enter.get(i,()) and before-host in (1,2)))


def contrast(player,i,r):
    """Center against written opportunities of this length at the same rank."""
    env = player.env
    x = site(env,i,r)
    assert x['attack']
    scored = priority.score(weights(),x)
    peers = []
    for j,s in enumerate(env.sl[:-1]):
        if (abs(s.d-x['duration'])>1e-6 or getattr(s,'hemi',False) or j in player.forced
                or protected(env,j,env.path[j][r]) or env.path[j][r] in env.enter.get(j+1,())):
            continue
        peers.append(priority.score(weights(),site(env,j,r))['total'])
    # Never compare to a longer note in the absence of an equal peer.
    center = mean(peers) if peers else scored['total']
    return dict(rank=r,site=x,parts=scored,center=center,n=len(peers),delta=scored['total']-center)


def adjust(player,i,head,z):
    """The inherited gate keeps free and plain, plus ornament when legal."""
    if (head not in (1,2) or player.school!='continuo' or player.placement=='off' or
            i in player.forced or player.env.reading or not player.pool20 or
            (head==1 and len(z)!=3) or (head==2 and len(z)!=len(player.pool20))):
        return z,None
    proposals = [q['rank'] for q in player.pool20]
    distinct = {r:contrast(player,i,r) for r in dict.fromkeys(proposals)}
    avg = mean(row['delta'] for row in distinct.values())
    # Bounded editorial transfer. Do not add the three rank scores together.
    tilt = ([0.,0.,.80*tanh(avg/1.5)] if head==1 else
            [.70*tanh((distinct[r]['delta']-avg)/1.5) for r in proposals])
    detail = dict(slot=i,head=head,ranks=proposals,scores=list(distinct.values()),
                  tilt=tilt,applied=enabled)
    return ([a+b for a,b in zip(z,tilt)] if enabled else z),detail


def remember(player,detail,decision):
    if detail is not None:
        detail.update(chosen=decision[0],probabilities=decision[1])
        player.log[-1].setdefault('priority05',[]).append(detail)
        if trace is not None:
            trace.append(detail)
