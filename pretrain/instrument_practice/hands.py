"""Bass viol in D. Course 1 is the high D, course 6 the low D."""
from collections import Counter
from math import hypot
from itertools import combinations, product
from functools import lru_cache

TUNINGS = {'viol': (62,57,52,48,43,38)}
FEATURES = ('open','high','shift','courses','span','strings','stops','outer','same','skips','rush')

SCALE_MM = {'viol': 680.}
CENTS = (0,76.048999,193.156857,310.264715,386.313714,503.421572,
         579.470571,696.578428,772.627428,889.735285,1006.843143,1082.892142)


def _cents(midi):
    return 1200*(midi//12)+CENTS[midi%12]


@lru_cache(None)
def fret_mm(kind, fret):
    """One tied fret shared across all six stopped courses, distance from nut."""
    if not 0 <= fret <= 7:
        raise ValueError('Outside tied frets')
    delta = sum(_cents(p+fret)-_cents(p) for p in TUNINGS[kind][:6])/6
    return SCALE_MM[kind]*(1.-2**(-delta/1200.))


def positions(kind, pitch):
    for course, base in enumerate(TUNINGS[kind],1):
        fret = pitch-base
        if 0 <= fret <= 7:
            yield course,fret


def fingering(shape):
    # No barré. A separate finger for each stopped course in a four-fret frame.
    if len(set(c for c,f in shape)) != len(shape):
        return None
    stops = sorted((f,-c,i) for i,(c,f) in enumerate(shape) if f)
    out = [0]*len(shape)
    if stops:
        low = max(1,stops[-1][0]-3)
        for n,(f,_,i) in enumerate(stops):
            finger = max(f-low+1,1+max(out))
            if finger>4 or f<low:
                return None
            out[i] = finger
    return tuple(out)


def reachable(kind, shape):
    """Check left-hand reach and string adjacency for one bow."""
    fingers = fingering(shape)
    if not shape or fingers is None or len(shape)>2:
        return False
    if any(not (1<=c<=len(TUNINGS[kind]) and 0<=f<=7) for c,f in shape):
        return False
    if len(shape)==2 and shape[0][0]-shape[1][0]!=1:
        return False
    # Axial reach in mm per finger separation. Conservative study limits.
    contacts = [(finger, fret_mm(kind,f)) for finger,(_,f) in zip(fingers,shape) if finger]
    return all(abs(x-y)<=(0.,52.,91.,118.)[abs(i-j)]
               for (i,x),(j,y) in combinations(contacts,2))


def _stops(kind, shape):
    return {i:(c,fret_mm(kind,f)) for i,(c,f) in zip(fingering(shape),shape) if i}


def hand_release(kind, before, after):
    """Seconds for a stopped-hand change, excluding bow preparation."""
    if not before or not after or before==after:
        return 0.
    a,b = _stops(kind,before),_stops(kind,after)
    if not a or not b or a==b:
        return 0.
    # Concurrent shifts and finger transfers. Approximate 10 mm lateral pitch.
    travel = abs(fret_mm(kind,frame(before))-fret_mm(kind,frame(after)))
    for i in a.keys() & b.keys():
        c,x = a[i]
        d,y = b[i]
        travel = max(travel,hypot(x-y,(d-c)*10.))
    return .008+travel/1650. if travel else 0.


@lru_cache(maxsize=2048)
def shapes(kind, bass, upper):
    return tuple(shape for shape in product(*(positions(kind,p) for p in (bass,)+upper))
                 if reachable(kind,shape))


def frame(shape):
    return max(1,max((f for c,f in shape),default=0)-3)


def describe(previous,shape,seconds,kind='viol'):
    # Units chosen to keep ordinary changes near one for regularization.
    frets = [f for c,f in shape if f]
    transfer = hand_release(kind,previous,shape)
    cross = abs(previous[0][0]-shape[0][0]) if previous else 0
    old = {(c,f,i) for (c,f),i in zip(previous,fingering(previous))}
    common = sum((c,f,i) in old for (c,f),i in zip(shape,fingering(shape)))
    span = fret_mm(kind,max(frets))-fret_mm(kind,min(frets)) if frets else 0.
    bass = shape[0][0]
    # A grip involving an outside string.
    outer = int(bass==6 or shape[-1][0]==1)
    skips = max(0,cross-1)
    rush = (transfer+.010*cross)*5/max(.15,seconds)
    return [int(shape[0][1]==0),sum(f*f for f in frets)/20,transfer/.040,cross,
            span/50,len(shape)-1,len(frets),outer,common,skips,rush]


def utility(weights,previous,shape,seconds,kind='viol'):
    return sum(a*b for a,b in zip(weights,describe(previous,shape,seconds,kind),strict=True))


def register(kind,pitch):
    for shift in (0,-12,12,-24,24):
        if any(positions(kind,pitch+shift)):
            return pitch+shift
    raise ValueError('Pitch outside the string model')


def plan_register(kind, pitches):
    """One octave per written pitch over an entire part, independent of its repeats."""
    notes = tuple(pitches)
    counts = Counter(notes)
    natural = {p:register(kind,p) for p in counts}
    if all(p==q for p,q in natural.items()):
        return natural
    # Transpose a run together in preference to flipping a step or isolating
    # an octave spike. A consistent octave shift costs one point per occurrence.
    choices = {p:[p+s for s in (0,-12,12,-24,24) if any(positions(kind,p+s))]
               for p in counts}
    links = {p:Counter() for p in counts}
    for p,q in zip(notes,notes[1:]):
        if p!=q:
            links[p][q] += 1
            links[q][p] += 1

    def cost(p,v,mapping):
        total = counts[p]*abs(v-p)/12
        for q,weight in links[p].items():
            old,new = p-q,v-mapping[q]
            if old!=new:
                total += weight*(abs(new-old)/12*(3 if abs(old)>2 else 10)
                                 + 5*(new*old<=0) + max(0,abs(new)-abs(old))/3)
        return total

    def refine(mapping, order):
        changed = True
        while changed:
            changed = False
            for p in order:
                best = min(choices[p],key=lambda v:cost(p,v,mapping))
                if cost(p,best,mapping)<cost(p,mapping[p],mapping)-1e-9:
                    mapping[p] = best
                    changed = True
        return mapping

    # Several starts escape clusters where changing one pitch in isolation loses.
    def total(mapping):
        return sum(cost(p,v,mapping)+counts[p]*abs(v-p)/12 for p,v in mapping.items())
    maps = [natural]
    for shift in sorted({v-p for p,v in natural.items()}|{0}):
        start = {p:min(vs,key=lambda v:abs(v-p-shift)) for p,vs in choices.items()}
        for order in (sorted(counts), sorted(counts,reverse=True)):
            maps.append(refine(start.copy(), order))
    return min(maps,key=total)


def options(kind,bass,pcs):
    # A compact realization of the sounding pitch classes above the bass.
    high = max(TUNINGS[kind])+7
    pitches = [(p,[n for n in range(bass+3,min(high,bass+19)+1) if n%12==p]) for p in sorted(pcs)]
    for _,notes in pitches:
        for upper in notes:
            yield from shapes(kind,bass,(upper,))
    yield from shapes(kind,bass,())


def pitches(kind,shape):
    return [TUNINGS[kind][c-1]+f for c,f in shape]
