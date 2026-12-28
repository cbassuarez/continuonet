"""Short runs of overlapping, alternating right-hand harpsichord keys."""
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import json
import math

MS = 960000  # microseconds x 960 PPQ per millisecond


@lru_cache(1)
def model():
    return json.loads(Path(__file__).with_name('trill180.json').read_bytes())


def sustainable(times, rule, margin=0):
    """Check every continuous window, including across the middle of a trill."""
    limits = rule['bounds']
    fast = 0
    for i, now in enumerate(times):
        if i >= 2:
            fast = fast+1 if now-times[i-2] < 145+margin else 0
            if fast > rule['run']:
                return False
        for k in range(1,i+1):
            floor = limits[k-1] if k <= len(limits) else k*rule['pace']
            if now-times[i-k] < floor+margin:
                return False
    return True


def timing(source, rule):
    """Move time out of the last strokes into the approach. Keep both edges."""
    start = source[0][0]
    scale = source[0][8]/MS
    times = [(r[0]-start)*scale for r in source]
    gaps = [b-a for a,b in zip(times,times[1:])]
    # Preserve the longer, more measured trill where the context demands it.
    closing = sum(gaps[-2:])
    target = max(rule['closing'], closing*.80)
    freed = max(0.,closing-target)
    tail = [target*.518, target*.482]
    lead = gaps[:-2]
    # Use the return pressure of the entire run. Keep later groups within
    # budget by borrowing from earlier gaps, never from another voice.
    for depth in (1.,.75,.50,.25,0.):
        step = [v+depth*freed/len(lead) for v in lead]
        step += [v+depth*(w-v) for v,w in zip(gaps[-2:],tail)]
        for width in range(3,len(step)):
            lower = (rule['bounds'][width-1] if width<=len(rule['bounds'])
                     else rule['pace']*width)
            need = max(0.,lower+3-sum(step[-width:]))
            if need:
                # Preserve the rhythm of the two closing strokes.
                step[-width] += need
                for i in range(len(step)-width):
                    step[i] -= need/(len(step)-width)
        on = [start+round(sum(step[:i])/scale) for i in range(len(step)+1)]
        on[-1] = source[-1][0]
        ms = [(a-start)*scale for a in on]
        if min(b-a for a,b in zip(ms,ms[1:])) < 61:
            continue
        if sustainable(ms,rule,1.):
            return on


def propose(source, ctx, rule):
    """Interpret over-legato as releases, never as extra attacks or longer bars."""
    if ctx['instrument']!='harpsichord' or len(source)<5:
        return source
    if any(r[3:5]!=('practice','R') for r in source):
        return source
    a,b = source[0][2], source[1][2]
    if not 0<abs(a-b)<=2 or any(r[2]!=(a,b)[j%2] for j,r in enumerate(source)):
        return source
    scale = source[0][8]/MS
    # The parent's detached motion reserves travel time for a single thumb.
    if all((v[0]-u[1])*scale>=27 for u,v in zip(source,source[1:])):
        return source
    on = timing(source,rule)
    if on is None:
        return source
    trial = []
    for i,(now,nxt) in enumerate(zip(on,on[1:])):
        # Leave some headroom beyond 49 ms for 5 ms saved-take rounding.
        hold = min(30.,.22*(nxt-now)*scale)
        if i+2<len(on):
            hold = min(hold,(on[i+2]-nxt)*scale-54.)
        else:
            hold = min(hold,(source[-1][1]-nxt)*scale-6.)
        lift = nxt + math.floor(hold/scale)
        if lift<=nxt or lift>=source[-1][1]:
            return source
        trial.append((now,lift,*source[i][2:]))
    return trial+[source[-1]]


def contacts(trial):
    return [(int(a*mpb),int(b*mpb),int(m)) for a,b,m,_,_,_,_,_,mpb in trial]


def stamp(notes, final_ticks):
    """Bind both pitches and every attack and lift relative to the first pluck."""
    t = notes[0][0]
    values = [(int(a-t),int(b-t),int(m)) for a,b,m in notes]
    # The held principal can cross a tempo change. Bind its exact lift on
    # the score clock, leaving all earlier lifts on the measured time axis.
    values[-1] = (values[-1][0], int(final_ticks), values[-1][2])
    return sha256(json.dumps(values,separators=(',',':')).encode()).hexdigest()


def certificate(notes, rule, final_ticks):
    n = len(notes)
    if not 5<=n<=15 or n%2==0:
        return None
    p,q = notes[0][2],notes[1][2]
    if not 0<abs(p-q)<=2 or any(m!=(p,q)[k%2] for k,(_,_,m) in enumerate(notes)):
        return None
    if not sustainable([(a-notes[0][0])/MS for a,_,_ in notes],rule):
        return None
    for i,(a,b,m) in enumerate(notes):
        if b<=a:
            return None
        if i+1<n:
            c,d,_ = notes[i+1]
            if c-a<=60*MS or not c<b<d or b-c>30*MS:
                return None
        if i+2<n and notes[i+2][0]-b<49*MS:
            return None
    return [n,p,q,stamp(notes, final_ticks)]


def permit(trial, rule):
    return certificate(contacts(trial),rule,trial[-1][1]-trial[-1][0])


def select(parent, ctx):
    settings = model()
    result = propose(parent,ctx,settings['limits'])
    if result is not parent and permit(result,settings['limits']) in settings['permits']:
        return result
    return parent


def arm(bed, trial):
    """Restrict the live exception to a verified, explicitly selected motion."""
    profile = model()
    if permit(trial,profile['limits']) in profile['permits']:
        bed.fast180 = {(u[0],u[1],v[0],v[2]) for u,v in zip(trial,trial[2:])}


def attack_ms(bed, old, tick, pitch, hand, kind):
    if (hand==old['hand']=='R' and kind==old['kind']=='practice' and
            (old['a'],old['u'],tick,pitch) in getattr(bed,'fast180',())):
        return model()['limits']['bounds'][1]
    return 146


def authorized(rows, ppq, score):
    """Recheck the complete gesture from MIDI, even after a signed join shifts it."""
    allowed = set()
    if ppq!=960:
        return allowed
    durations = {(a,b,m):v-u for (a,b,m,h),(u,v,_,_) in zip(rows,score) if h==2}
    info = model()
    for permit in info['permits']:
        n,p,q,_ = permit
        keys = [(a,b,m) for a,b,m,h in rows if h==2 and m in (p,q)]
        for i in range(len(keys)-n+1):
            if keys[i][2]!=p or keys[i+1][2]!=q:
                continue
            trial = keys[i:i+n]
            if certificate(trial,info['limits'],durations[trial[-1]])==permit:
                allowed.update((a,b,c,m) for (a,b,m),(c,_,_) in zip(trial,trial[2:]))
    return allowed
