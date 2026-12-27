"""Consider a change of register at explicit clause starts within the same cadence solver."""
from collections import Counter
from contextlib import ExitStack
import math

import keyaudit
import legacy06
import numpy as np
from .arrival24 import solve as perform
from r022.travel import centre, observation, proposal, try_arm
from .fixed24 import examine
from .physical.physical24 import analyze
from .join import join24


def posture(p,event):
    return analyze(p,keyaudit.decode(legacy06.encode(p)),clauses=(event,))


def obligations(p):
    # Actual approaches, including the quality of an explicitly marked local fifth.
    return [(r['event'],r['degree'],r['family']) for r in p['round022']['details']['approaches']]


def select(base,event,packet,respond):
    original=base['round022']
    before=observation(base,event)
    audit=dict(event=event,stage='before_explicit_stroke',origin=original['sha256'],before=before,attempts={},selected='original')
    if before['choice']!='near':
        audit.update(reason='existing crossing or unsupported posture')
        return base,audit
    prior=next(s for s in reversed(base['structure']) if s['event']==event-1)
    direction=1 if centre(prior['voicing'])<67 else -1
    source=posture(base,event)
    scores=join24.predict(base,event,coarse='recent_float')
    if not scores:
        audit.update(reason='insufficient outgoing evidence')
        return base,audit
    audit.update(probabilities=scores,direction=direction)
    offers={original['sha256']:('near',base,'near')}
    def solve(job):
        # Reuse the complete reader proposal, including cadence ranking, memory,
        # actual figure and finger checks and any previously committed change.
        return perform(job,respond)
    for arm in ('shift','thin','breath'):
        row=audit['attempts'][arm]={}
        try:
            candidate,sound=try_arm(packet,solve,base,event,direction,arm)
            trace=candidate['round022']
            if obligations(candidate)!=obligations(base) or any(
                    r['faults'] for r in trace['details']['approaches']):
                raise ValueError('interrupted local destination')
            if candidate['registration']!=base['registration']:
                raise ValueError('changed stops')
            candidate,check=examine(base,source,candidate,event)
            row.update(guard=check,sound=join24.describe(sound),sha256=trace['sha256'])
            if not check['passed']:
                row['declined']=' / '.join(check['errors'])
                continue
            if trace['sha256'] in offers:
                row['duplicate']=offers[trace['sha256']][0]
                continue
            offers[trace['sha256']]=(arm,candidate,row['sound']['joint'])
        except (AssertionError,ValueError,legacy06.Rejected) as exc:
            row['declined']=str(exc)[:180] or 'native verification'
    # Never give a class extra probability because two different gestures offered it.
    counts=Counter(k for a,p,k in offers.values())
    mass=np.array([scores[k]/counts[k] for a,p,k in offers.values()],float)
    if not all(math.isfinite(x) and x>=0 for x in mass) or mass.sum()<=0:
        raise ValueError('Invalid movement distribution')
    mass/=mass.sum()
    rng=np.random.default_rng([base['seed'],event,2201])
    arm,q,kind=list(offers.values())[rng.choice(len(offers),p=mass)]
    audit.update(conditional=dict(zip((a for a,p,k in offers.values()),mass.tolist())),
                 selected=arm,joint=kind,sha256=q['round022']['sha256'])
    return q,audit


def plan(p,events,packet,respond):
    decisions=[]
    with ExitStack() as stack:
        for event in sorted(events):
            before=p
            p,row=select(before,event,packet,respond)
            decisions.append(row)
            if p is not before:
                stack.enter_context(proposal(before,event,row['direction'],row['selected']))
    return p,decisions
