"""Free keyboard gestures. Work in seconds until the final keybed conversion."""
from functools import lru_cache
import json
from pathlib import Path
import numpy as np

# The trajectory can choose a new tempo at the next event. A Bed clock
# stores integer microseconds times PPQ, independent of either tempo.
SECOND = 960_000_000


def curve(seed, event, mode, index):
    """One sweep gathers, crests and relaxes before the next begins.

    Windows of several turns have unequal length. Their speed carries over
    changes of harmony, and a window ends at the next one's initial speed.
    Phase refers to hand motion, never to the bass or the time signature.
    """
    number = {'wave':0,'circle':1,'arc':2,'fan':3,'combined':4,'collect':5}[mode]
    block, pos = divmod(index, 24)
    return window(seed, event, number, block)[pos]


@lru_cache(128)
def window(seed, event, number, block):
    def draw(k):
        return np.random.default_rng([seed, event, number, k, 59101])
    rng = draw(block)
    slow = float(rng.uniform(.096,.113))
    if not block:
        slow += .012
    following = float(draw(block+1).uniform(.096,.113))
    dip = int(rng.integers(7,18))
    quick = float(rng.uniform(.078,.082))
    # Passage out of the turn takes longer than the interior of the sweep.
    # A little unequal touch follows the hand, independent of the envelope.
    lean = float(rng.uniform(-.004,.004))
    gaps = []
    for j in range(24):
        u = abs(j-dip)/(dip if j<dip else 24-dip)
        g = quick + ((slow if j<dip else following)-quick)*u*u
        g += lean*(-1)**j + float(rng.uniform(-.003,.003))
        gaps.append(max(.0785,g))
    return tuple(gaps)


def run(p, request, previous, event):
    """Keep the next unrounded attack in absolute time across a chord.

    If the next key would have to lift immediately, play it on the
    incoming harmony. Only a deliberate repetition needs a full reset.
    """
    start, mode = request['event'], request['mode']
    kb = p.kb
    a, b = kb.abs(p.a), kb.abs(p.b)
    t, j = previous['carry59'] if previous else (a,0)
    if not a <= t < b:
        return [], None
    final = event+1 == start+request['count']
    crossing = request.get('bridge') if event==start else None
    # Only the end of the entire passage needs room for an unknown new grip.
    room = round((.094 if final else .043)*SECOND)
    active = []
    while t < b:
        if t <= b-room:
            active.append(t)
        elif not final:
            t = b+round(.006*SECOND + .19*(b-t))
            break
        t += round(curve(p.env.seed,start,mode,j)*SECOND)
        j += 1
    # The repeat must lift before the bar and come back after it. A
    # neighbor instead stays down across the bass until just before return.
    if crossing and active:
        if crossing=='repeat':
            if b-active[-1] < .076*SECOND:
                active.pop()
            if active and t-active[-1] < .151*SECOND:
                t = active[-1] + round(.157*SECOND)
        t = max(t,b+round((.023 if crossing=='neighbor' else .021)*SECOND))
    # Leave a real separation from a written bass even when rounding.
    if t-b < .003*SECOND:
        t = b+round(.003*SECOND)
    times = [p.a+round((x-a)/kb.mpb) for x in active]
    return times, [t,j]


@lru_cache(1)
def rates():
    return json.loads(Path(__file__).with_name('pace59.json').read_bytes())


def shake(gap, school, index):
    """Preserve the learned prefix response. Bias its speed toward brisk takes."""
    med, quick = rates()[school]['ms']
    # Keep space for an appui, especially in the French reading. The smooth
    # floor preserves small asymmetries near the speed limit of a two-key turn.
    g = gap*1000.
    goal = quick + (g-med)*(.63 if index==0 else .46)
    ceiling = (149 if school=='couperin' else 122) if not index else 108
    soft = lambda z: 4.*float(np.logaddexp(0,z/4.))
    return (.0755+(soft(goal-75.5)-soft(goal-ceiling))*.001)


def finish(p, i, mode, space, grip, aux):
    """Resolve first. Fit a complete gesture, release it and leave the chord."""
    rng = np.random.default_rng([p.env.seed,i,59053])
    school = 'couperin' if p.school=='couperin' else 'continuo'
    lead = min(space*.44,float(rng.uniform(.208,.335)))
    principal = grip[-1]
    def oscillate(count):
        # The same measured contour source as a free upper-hand shake.
        from beats15 import sample
        shape, mid, source = sample(school,count,aux<principal,rng)
        return [shake(float(x)*mid,school,j) for j,x in enumerate(shape)]
    if mode=='neighbor':
        return lead,[aux,principal],[float(rng.uniform(.080,.111))]
    if mode=='flourish':
        count = 9 if space>=1.6 else 5
        seq = [aux,principal]*((count+1)//2)
        gaps = oscillate(count)
    else:
        # Settle the lower fingers on their final notes, then shake above.
        turns = 10 if space>=2.48 else 6
        seq = [grip[k%4 if k%4<3 else 1] for k in range(3,3+turns)]
        seq += [grip[1],principal,aux,principal,aux,principal]
        gaps = [curve(p.env.seed,i,mode,j) for j in range(turns+1)] + oscillate(4)
    # A tight ending may borrow part of the lead, never the ringing tail.
    lead = min(lead,space-.185-sum(gaps))
    if lead < .18:
        return None
    return lead,seq,gaps


def broken(seed,slot,size,available):
    """A freely broken grip with room to rest. No extra draw on the main stream."""
    rng = np.random.default_rng([seed,slot,59021])
    gaps = rng.uniform(.049,.102,size-1)
    steps = np.cumsum(gaps)
    return [0.] + [float(x)/available for x in steps]


def brush(seed, slot, keys):
    """Short up-down-up attacks, each followed by a real whole-hand release."""
    rng = np.random.default_rng([seed,slot,59086])
    t = float(rng.uniform(11,23))
    out = []
    for turn in range(3):
        order = keys[::-1] if turn==1 else keys
        # Give the returning hand a shorter path. End the first two strokes
        # with the last key still down and leave the final chord to ring.
        # Separate the attacks in the 60 ms hand audit, including PPQ rounding.
        a,b = rng.uniform(62.5,69 if turn==1 else 82,2)
        width = float(a+b)
        release = t+width+float(rng.uniform(64,78))
        for j, (m,offset) in enumerate(zip(order,(0,float(a),width),strict=True)):
            final = turn==2
            out.append((m,t+offset,None if final else release+7*j,
                        'principal' if final else 'brush'))
        t = release+14+float(rng.uniform(78,99))
    return out


def approach(pitches, keys, m, count):
    """Find a legal short lead into a common tone if the free sweep reached it early."""
    k = len(pitches)-count-1
    if k<=0 or not set(keys)<=set(pitches[:k+1]):
        return False
    if pitches[k]!=m and abs(pitches[k]-m)<=9:
        return True
    prev = pitches[k-1]
    choices = [x for x in keys if x not in (prev,m) and abs(x-m)<=9 and
               set(keys)<=set(pitches[:k]+[x])]
    if not choices:
        return False
    pitches[k] = min(choices,key=lambda x:abs(x-m)+abs(x-prev))
    return True
