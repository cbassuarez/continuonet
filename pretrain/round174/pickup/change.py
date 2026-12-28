"""Carry the common tone when a pickup leads up a fourth."""
from contextlib import contextmanager, nullcontext
from functools import wraps
from collections import Counter
from . import policy

from . import voice as previous, weight as w

def options(base):
    old = previous.choices(base)
    if old or len(base['structure']) < 3:
        return old
    s, z = base['structure'][:2]
    if (not s['beat'] or z['beat'] or s['event'] == z['event']
            or any(q['role'] != '_' or q['must'] for q in (s, z))):
        return []
    num, den = base['time_signature']
    tick = round(960*z['t'])
    pulse = 3840 * (3 if den == 8 and num >= 6 and num % 3 == 0 else 1) / den
    seconds = tick * base['trajectory'][0]['mpb'] / 960e6
    if tick > pulse or not .20 <= seconds <= 1.5:
        return []
    low, high = [r[0] for r in base['bass'][:2]]
    if high - low != 5:
        return []
    grip, target = (sorted(q['voicing']) for q in (s, z))
    if len(grip) != 3 or len(set(grip)) != 3 or len(target) != 3:
        return []
    if {(m - low) % 12 for m in grip} not in ({0, 3}, {0, 4}, {0, 3, 7}, {0, 4, 7}):
        return []
    if {(m - high) % 12 for m in target} not in ({0, 3, 7}, {0, 4, 7}):
        return []
    shared = set(grip) & set(target)
    if len(shared) != 1:
        return []
    common, = shared
    if (common - low) % 12:
        return []
    table = {}
    for n in base['actions']:
        table.setdefault(n['i'], []).append((round(960*n['on']), round(960*n['end']),
                                             n['m'], n['hand'], n['kind']))
    lead = sorted(n for n in table.get(0, []) if n[3] == 'R')
    beat = [n for n in table.get(1, []) if n[3] == 'R']
    if any(n[4] not in ('place', 'spread') and not (n[4] == 'ornament' and n[2] == common)
           for n in lead):
        return []
    thirds = [n for n in lead if (n[2] - low) % 12 in (3, 4)]
    if not thirds or sorted(set(n[2] for n in lead)) != grip:
        return []
    singing = thirds[0]
    if singing[0]*seconds/tick > .12 or (singing[1]-singing[0])*seconds/tick < .15:
        return []
    others = [n for n in lead if n[2] != common and n != singing]
    link = [n for n in lead if n[2] == common]
    if len(others) != 1 or any(n[1] > tick for n in others + [singing]):
        return []
    if not any((n[2] - high) % 12 in (3, 4) and n[2] in target
               and (n[0]-tick)*base['trajectory'][1]['mpb']/960e6 < .12 for n in beat):
        return []
    plans = []
    # The only transferable pitch belongs to both grips. Any other
    # dormant pickup support ends by the bar and stays off on beat one.
    if (len(link) == 1 and (link[0][1]-tick)*base['trajectory'][1]['mpb']/960e6 >= .10
            and not any(n[2] == common and n[0] < link[0][1] for n in beat)):
        plans.append(('single', others + link, [common]))
    if len(link) == 1 or (len(link) == 2 and link[0][4] in ('place', 'spread')
                          and link[0][1] < link[1][0] and link[1][4] == 'ornament'
                          and link[1][1] <= tick):
        plans.append(('connected', others, []))
    return [dict(kind=kind, change=True, tick=tick, events=table, grip=grip, target=target,
                 bass=low, common=common, third=singing[2], dropped=[others[0][2]], defer=move, arrive=move,
                 starts={n[2]: n[0] for n in remove}, ends={n[2]: n[1] for n in remove})
            for kind, remove, move in plans]


def permitted(p, i, plan):
    from r122 import speak122
    from r083 import intent83
    state = speak122._request.get()
    e = p.env
    if not state or i or not p.kb.cad or e.organ or not e.guarded or len(e.sl) < 3:
        return False
    s, z = e.sl[:2]
    sig = e.tag.get('time_signature')
    if (not sig or not s.beat or z.beat or s.cycle != z.cycle or s.event == z.event
            or abs(s.beat+s.d-4*sig[0]/sig[1]) > 1e-6 or abs(z.t-s.d) > 1e-6
            or s.b != plan['bass'] or z.b-s.b != 5 or p.b != plan['tick']):
        return False
    if state['keep'] is not None and e.sl[2].event >= state['keep']:
        return False
    for j, slot in enumerate((s, z)):
        if (slot.role != '_' or slot.must or slot.part or e.score[slot.event]['multi']
                or j in state['fixed'] or j in p.omit or j in p.kb.cad.starts or j in p.kb.cad.land
                or intent83.prior(j) or e.carry[j] or e.enter[j] or e.leave[j]
                or getattr(slot, 'to_end', False) or getattr(slot, 'hemi', 0)):
            return False
    if getattr(s, 'arrival', None) or getattr(s, 'approach', None):
        return False
    return (sorted(e.path[0]) == plan['grip'] and sorted(e.path[1]) == plan['target']
            and plan['third'] % 12 == s.degrees[3])


def propose(p, i, events, plan, seen):
    if not plan.get('change'):
        return previous.propose(p, i, events, plan, seen)
    if not p:
        return events
    from r034 import commit34
    import grips04
    if i == 0:
        if not permitted(p, i, plan):
            return events
        upper = [r for r in events if r[3] == 'R']
        promised = commit34.promises(p.log)
        if (sorted(set(r[2] for r in upper)) != plan['grip']
                or any((r[0], r[2]) in promised for r in upper)
                or any(r[4] not in ('place', 'spread') and not (
                    r[2] == plan['common'] and r[4] == 'ornament' and not plan['arrive']) for r in upper)):
            return events
        trial = [r for r in events if r[3] != 'R' or r[2] not in plan['starts']]
        if not grips04.feasible(p, i, trial):
            return events
        p.changePickup = True
        seen.append('pickup')
        return trial
    if not getattr(p, 'changePickup', False):
        return events
    if i > 1:
        return w.reserve(p, i, events, plan)
    if p.a != plan['tick'] or sorted(p.env.path[i]) != plan['target']:
        return events
    if any(n['m'] in plan['arrive'] for n in p.held):
        return events
    promised = commit34.promises(p.log)
    trial = list(events)
    for m in plan['arrive']:
        matches = [r for r in trial if r[3] == 'R' and r[2] == m and r[0] < plan['ends'][m]]
        if len(matches) > 1 or any(r[4] not in ('place', 'spread')
                                   or (r[0], m) in promised for r in matches):
            return events
        if matches:
            trial.remove(matches[0])
    # A left-hand ornament can still be pending at this stage. Only
    # reserve the right-hand rows here and compare both hands at the end.
    right = [r for r in trial if r[3] == 'R']
    expected = [r for r in plan['events'][i] if r[3] == 'R']
    fixed = w.reserve(p, i, right, dict(plan, events={i: expected}))
    if fixed != right:
        trial = [r for r in trial if r[3] != 'R'] + fixed
    trial += [(p.a, min(plan['ends'][m], p.b), m, 'R', 'place', True) for m in plan['arrive']]
    if not grips04.feasible(p, i, trial):
        return events
    seen.append('beat')
    p.weightedArrival = True
    return trial


def select(base, plans, kw):
    return plans if plans[0].get('change') else previous.select(base, plans, kw)


@contextmanager
def same_hand(base, plan):
    """Offer the original finger on the common key, subject to the native verifier."""
    import substitution15
    solve = substitution15.solve.current()
    fingers = {}
    for row in base['fingering']['assignments']:
        if row['track'] != 2 or 'transfer' in row:
            continue
        if row['tick'] >= plan['tick'] or row['pitch'] != plan['common']:
            continue
        tick = plan['tick'] if plan['arrive'] else row['tick']
        fingers[tick, row['end'], row['pitch']] = row['finger']
    def candidate(notes, tempos, ppq):
        notes = list(notes)
        result = solve(notes, tempos, ppq)
        if not result['passed']:
            return result
        old = result['assignments']
        updated = [dict(n, finger=fingers.get((n['tick'], n['end'], n['pitch']), n['finger']))
                   if n['track'] == 2 and 'transfer' not in n else n for n in old]
        if old != updated and substitution15.verify(notes, tempos, ppq, updated):
            return dict(result, assignments=updated)
        return result
    with substitution15.solve.using(candidate):
        yield


def test(read, args, kw, base, slots, plan):
    if not plan.get('change'):
        return previous.test(read, args, kw, base, slots, plan)
    with same_hand(base, plan):
        new, failed, seen = previous.test(read, args, kw, base, slots, plan)
    if not failed and ('pickup' not in seen or 'beat' not in seen):
        failed['incomplete'] = True
    return new, failed, seen
