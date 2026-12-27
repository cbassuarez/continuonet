"""R022 written time and landing descriptors. No learned weights or playback data."""
from fractions import Fraction
from math import isclose


def signature(p):
    """Keep numerator and denominator distinct even when a player's period is in quarters."""
    raw = p.get('time_signature')
    fallback = p.get('meter')
    source = 'explicit'
    if raw is None and isinstance(fallback, str) and '/' in fallback:
        raw = fallback
    if isinstance(raw, str):
        raw = raw.split('/')
    if raw is None:
        duration = Fraction(str(fallback))
        source = 'quarter_count'
        raw = [(duration.numerator), 4 * duration.denominator]
    n,d = map(int, raw)
    if n < 1 or d < 1 or d & (d-1):
        raise ValueError('Invalid time signature')
    if fallback is not None and '/' not in str(fallback) and not isclose(float(fallback), 4*n/d):
        raise ValueError('The signature and written bar length disagree')
    return n,d,source


def pulse(n,d,beat):
    """beat is the offset in quarter-note units within the written bar."""
    compound = n >= 6 and n % 3 == 0
    units = 3 if compound else 1
    count = n // units
    length, width = 4*n/d, 4*units/d
    pos = round(float(beat) % length, 9)
    if isclose(pos,length,abs_tol=1e-8):
        pos = 0.
    k = pos / width
    if isclose(k,round(k),abs_tol=1e-8):
        k = float(round(k))
    down = k == 0
    if down:
        strength = 'downbeat'
    elif k.is_integer():
        strength = 'secondary' if count == 4 and k == 2 else 'pulse'
    elif isclose(k * (3 if compound else 2), round(k * (3 if compound else 2)),abs_tol=1e-7):
        strength = 'subdivision'
    else:
        strength = 'offgrid'
    name = {1:'single',2:'duple',3:'triple',4:'quadruple'}.get(count,'other')
    return dict(meter=f'{n}/{d}', group=('compound_' if compound else 'simple_') + name,
                bar_q=length, pulse_q=width, pulses=count, pulse=int(k)+1, beat_q=pos,
                fraction=round(k-int(k),8), accent=down, strength=strength)


def describe(p):
    """One row per written bass. The closest goal within two events sets phase and ending.

    A structurally final event need not be a cadence. Cross-repeat harmonic arrivals can
    belong to the following pass. Preserve the literal last event as boundary_after.
    """
    n,d,source = signature(p)
    bass = p['bass']
    slots = p.get('structure',[])
    primary = {s['event']:s for s in slots if s.get('part',0) == 0}
    cycles = [primary.get(i,{}).get('cycle',0) for i in range(len(bass))]
    last = len(bass)-1
    boundaries = {i:'turnaround' for i in range(last) if cycles[i] != cycles[i+1]}
    if bass:
        boundaries[last] = 'stop'
    goals = {}
    cross = set()
    for c in p.get('cadential',{}).get('cadences',[]):
        slot = c['arrival']
        if not 0 <= slot < len(slots):
            raise ValueError('Cadence references an unknown figure slot')
        s = slots[slot]
        i = s['event']
        if not 0 <= i <= last:
            raise ValueError('Figure references an unknown bass')
        wraps = i>0 and cycles[i-1] != cycles[i] and c.get('level') == 'turnaround'
        if wraps:
            cross.add(i-1)
        location = 'stop' if i == last else 'turnaround' if wraps else boundaries.get(i,'inside')
        goals[i] = (location,c['kind'],float(s['t']),int(s.get('part',0)))
    for i,kind in boundaries.items():
        if i not in cross:
            goals.setdefault(i,(kind,None,float(bass[i][1]),0))
    rows = []
    for i,(_pitch,on,duration,*_) in enumerate(bass):
        s = primary.get(i,{})
        meter = pulse(n,d,s.get('beat',on))
        target = next((j for j in range(i,min(i+3,len(bass))) if j in goals),None)
        ending,kind,at,part = goals.get(target,('inside',None,None,None))
        steps = None if target is None else target-i
        gap = None if at is None else round(at-on,8)
        phase = {0:'arrival',1:'approach',2:'preparation',None:'continuing'}[steps]
        # A figure that resolves later over the same bass has its own offset.
        rows.append(dict(i=i, **meter, signature_source=source, cycle=cycles[i],
                         phase=phase, ending=ending, boundary_after=boundaries.get(i,'inside'),
                         kind=kind, goal=target, goal_part=part, to_goal=steps, to_goal_q=gap,
                         to_goal_pulses=None if gap is None else round(gap/meter['pulse_q'],8),
                         duration_q=duration))
    return rows
