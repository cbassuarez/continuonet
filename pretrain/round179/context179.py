"""Contextual choices for a selected two-key gesture before hand commitment."""
from functools import lru_cache
import json
import math
from pathlib import Path
from statistics import mean

import gesture176 as g


@lru_cache(1)
def prior():
    return json.loads(Path(__file__).with_name('shape179.json').read_bytes())


def clamp(x, lo=0., hi=1.):
    return max(lo, min(hi, x))


def context(piece, rows):
    """Read the score clock, existing contacts and occupied fingers as constraints."""
    row = rows[0]
    slot = piece['structure'][row[5]]
    at = row[0] / 960
    until = rows[-1][0] / 960
    upper = [a for a in piece['actions'] if a['hand']=='R' and
             not (a['i']==row[5] and a['kind']=='practice')]
    occupied = sum(a['on'] <= at+.005 and a['end'] > at+.08 for a in upper)
    prior_attacks = sum(at-3 <= a['on'] < at for a in upper)
    moving = sum(at+.07 < a['on'] < until for a in upper)
    tag = piece['round024']
    return dict(meter=tuple(piece['time_signature']), beat=slot['beat'],
                style=tag['style'], school=tag['school'], florid=tag['florid'],
                instrument=piece['instrument'], quarter=row[8]/1e6,
                held=occupied, prior=prior_attacks, moving=moving)


def character(c):
    """Context is a musical policy. Audio supplies the distribution of strokes."""
    num,den = c['meter']
    compound = den == 8 and num in (6,9,12)
    pulse = c['quarter'] * (1.5 if compound else 4/den)
    phase = c['beat'] / (1.5 if compound else 4/den)
    placed = abs(phase-round(phase)) < .05
    strong = placed and abs(c['beat']) < .05
    density = clamp((c['prior'] + 2*c['moving'])/8)
    weight = {'passacaille':.96, 'pavane':.68, 'chaconne':.43, 'folia':.32,
              'gigue':.08, 'sicilienne':.55}.get(c['style'],.42)
    gathering = clamp(.12 + .32*strong + .46*weight - .32*density +
                      .12*(c['school']=='couperin') + .12*compound)
    space = prior()['pace'] + .003 + .018*weight + .012*strong + .006*compound
    space += .007*(c['instrument']=='organ') + .005*c['held'] - .011*density
    space += .011*(.75-c['florid']) + .011*clamp((pulse-.6)/.5)
    return pulse, gathering, space, weight, density


def proportions(n, gathering):
    model = prior()
    weights = [a+(b-a)*gathering for a,b in zip(model['quick'],model['gather'])]
    out = []
    for i in range(n):
        x=i/(n-1)
        f=(i==0,i==1,(1-x)**2,x,(-1)**i,(x-.5)*(-1)**i,i==n-1)
        out.append(math.exp(sum(z*w for z,w in zip(f,weights))))
    return [x/mean(out) for x in out]


def allocate(total, curve, floor, pair):
    """Preserve the whole preferred contour where possible, including pair recovery."""
    n=len(curve)
    if total < n*floor or total < n*pair*.5:
        return None
    # Reserve a little additional time for the final unpaired stroke.
    values=[total*x/sum(curve) for x in curve]
    for _ in range(45):
        first=values[:]
        for i in range(n):
            values[i]=max(floor,values[i])
        for i in range(n-1):
            delta=max(0.,(pair-values[i]-values[i+1])/2)
            values[i]+=delta
            values[i+1]+=delta
        drift=(sum(values)-total)/n
        values=[x-drift for x in values]
        if max(abs(a-b)for a,b in zip(values,first))<1e-7:
            break
    return values


def plans(rows,c):
    """Offer an active span and whole pairs. A late turn can keep its opening ringing."""
    pulse,gather,pace,weight,density = character(c)
    scale=rows[0][8]/g.UNIT
    full=(rows[-1][0]-rows[0][0])*scale
    room=(min(rows[-1][1],rows[0][6]+rows[0][7])-rows[0][0])*scale
    travel=all((b[0]-a[1])*scale>=.027 for a,b in zip(rows,rows[1:]))
    bite=len(rows)==3
    if bite:
        # A long stationary support can accommodate a compact burst. Keep
        # the initial chord established, the lift and all outside voices.
        span=min(room*.45,pulse*(.55 if c['meter'][0]%2==0 else .46))
        span=max(full,span)
        pace=max(.086,pace-.023)
        count=6 if span>=.525 and not travel else 4
        for n in range(count,1,-2):
            yield 'bite',n,span,0.,.34,travel
        return
    if travel:
        # A single occupied thumb must travel between the two keys. Leave
        # the principal ringing before moving it. Do not sustain rapid shifts.
        n=4 if full>=.76 else 2
        active=min(full,pulse*(.64 + .24*(1-weight) - .10*density))
        active=max(active,(n-1)*.142)
        yield 'late',n,full,max(0.,full-active),gather,True
        return
    # A strong landing and quiet approach can bear longer initial values.
    # Moving voices favor a shorter, less emphatic flourish.
    options=[]
    for n in (4,6,8,10,12,14):
        avg=full/n
        if avg < (.079 if c['moving'] else .081) or avg > .175:
            continue
        # A complete pair may divide a simple pulse or a compound group.
        per_pulse=pulse/(2*avg)
        metric=abs(per_pulse-round(per_pulse))
        cost=abs(math.log(avg/pace))+.11*metric+.065*max(0,n-10) + .09 * density * (avg > pace)
        options.append((cost,n))
    for _,n in sorted(options):
        yield 'spread',n,full,0.,gather,False


def shapes(rows,c,trace=None):
    if len(rows) not in (3,9) or not g.alternating([x[2]for x in rows]):
        return
    if len({x[3:9] for x in rows})!=1 or rows[0][3:5]!=('practice','R'):
        return
    scale=rows[0][8]/g.UNIT
    start=rows[0][0]
    lifts=[b[0]-a[1]for a,b in zip(rows,rows[1:])]
    if min(lifts)<0:
        return
    for kind,n,span,lean,gather,travel in plans(rows,c):
        opening=lean if kind=='late' else (.143 if kind=='bite' and n>=4 else 0.)
        size=n-int(opening>0)
        if size<2 or span<=opening:
            continue
        for proportion in (gather, .5*gather, min(1.,gather+.2)):
            curve=proportions(size,proportion)
            # Preserve the typical inter-stroke contrast as a coordinated
            # change of finger emphasis. Dampen the effect for thumb travel.
            depth=prior()['contrast']*(.12 if travel else .36)
            direction=1 if c['beat']>0 or c['moving'] else -1
            for i in range(1,size):
                group=(i-1)/max(1,size-2)
                shape=math.cos(math.pi*group)*(-1)**i
                curve[i]*=math.exp(direction*depth*shape)
            body=allocate(span-opening,curve,
                          .122 if travel else .063,.150)
            if not body:
                continue
            timing=([opening]if opening else [])+body
            times=[start+round(sum(timing[:i])/scale) for i in range(n+1)]
            if kind!='bite':
                times[-1]=rows[-1][0]
            actual=[(v-u)*scale for u,v in zip(times,times[1:])]
            if min(actual)<(.120 if travel else .061):
                continue
            if min(a+b for a,b in zip(actual,actual[1:])) < .147:
                continue
            if mean(actual[-2:])>=.91*mean(actual[:2]):
                continue
            result=[]
            for j,(a,b) in enumerate(zip(times,times[1:])):
                lift=lifts[j%len(lifts)]
                if not travel:
                    lift=max(round(.009/scale),min(lift,round(.20*(b-a))))
                result.append((a,b-lift,*rows[j%2][2:]))
            result.append((times[-1],*rows[-1][1:]))
            if min((b-a)*scale for a,b,*_ in result)<.036:
                continue
            if result[-1][0]>=rows[0][6]+rows[0][7]:
                continue
            if trace is not None:
                trace.append((kind,n,[round(1000*x) for x in actual]))
            yield result
