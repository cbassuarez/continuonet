"""A private, opt-in substitution at R008's chosen unbound ending.

The two switches are process-local. Enable once before play.perform. The
filtered contour list is editorial. Source repetitions confer no extra weight.
"""
import json
import math
from functools import lru_cache
from pathlib import Path

import numpy as np

enabled = False
use_prior = False
IDS = ('de-js-09', 'de-js-10', 'de-ma-iv12', 'de-ma-iv13',
       'fr-a-201', 'fr-a-202', 'de-ma-v05a', 'it-dir-tremolo-sem',
       'de-js-01', 'fr-a-101', 'de-js-04', 'de-ma-iv23a', 'de-ma-vi07')
# These are exploratory shares of an already selected ornament. The first
# alternative keeps the ordinary chord. No trigger is added to a plain slot.
BASE = dict(plain=.16, lean=.23, slide=.12, bite=.19, shake=.19, turn=.11)


@lru_cache(None)
def read(name):
    return json.loads(Path(__file__).with_name(name).read_text())


def realize(player, i, q, events, row, rng):
    """One clock draw per admitted contour, with constraints in MIDI ticks."""
    import grace_clock, adapter, group15
    kb = player.kb
    env = player.env
    slot = env.sl[i]
    steps = row['steps']
    host = q['home']
    valid = q['valid04']
    if not all(k in valid for k in steps):
        return None
    if row['context'] == 'passing':
        # Diruta's specific descending model over a quarter.
        if slot.d != 1 or valid.get(row['next_step']) != env.path[i+1][q['rank']]:
            return None
    keys = [valid[s] for s in steps]
    a = events[q['j']][0]
    b = q['routes']['space']['events'][-1][1]
    if row['family'] == 'lean':
        row = dict(row, quick=True)
    contacts = grace_clock.contacts(row, keys, kb.sec(b-a), rng,
                                    read('gestures.json'), adapter.model())
    if not contacts:
        return None
    ready = {}
    result = []
    last = a-1
    for m, start, end in contacts:
        t, u = a+kb.ticks(start), a+kb.ticks(end)
        if t <= last or t < ready.get(m, a) or u > b or u-t < kb.ticks(.035):
            return None
        if m % 12 not in slot.pcs and u-t > kb.ticks(.177):
            return None
        ready[m] = max(u+kb.ticks(.051), t+kb.ticks(.148))
        if m != host and m in env.path[i+1] and ready[m] > player.b:
            return None
        result.append((t, u, m, 'R', 'grace04', True))
        last = t
    if group15.regular([x[0] for x in result], player.b):
        return None
    if host % 12 in slot.must:
        # Preserve the inherited coverage rule with a margin. A delayed
        # principal must be present well before the end of this harmony.
        covered = [(t,u) for t,u,m,*_ in result if m == host]
        if (sum(u-t for t,u in covered) < .26*(player.b-player.a) or
                covered[0][0]-player.a > .36*(player.b-player.a)):
            return None
    return result


def replace(player, i, q, events):
    """Return None to keep the original R008 route. Mutate only this local log."""
    if (not enabled or player.school != 'continuo' or player.without_time or
            i in player.level or i in player.forced or getattr(player, 'clock', 'off') == 'off' or
            player.kb.memory.feel == 'straight' or getattr(player, 'reading21', False)):
        return None
    env, kb = player.env, player.kb
    s = env.sl[i]
    if (hasattr(s, 'approach') or i in kb.cad.starts or i in kb.cad.land or
            env.enter[i] or env.carry[i] or env.leave[i] or env.enter[i+1]):
        return None
    import grace_prior
    rank, host = q['rank'], q['home']
    before = min(player.lastKeys, key=lambda p: abs(p-host)) if player.lastKeys else None
    after = env.path[i+1][rank]
    context = [host, s.b, before, after, s.d, s.beat == 0]
    options = {'plain': [None]}
    for j, row in enumerate(read('contours04.json')):
        rng = np.random.default_rng([player.seed, i, rank, 42004, j])
        line = realize(player, i, q, events, row, rng)
        if line:
            options.setdefault(row['family'], []).append((row, line))
    if len(options) < 2:
        return None
    # Do not use raw mark rates as the odds for continuo. A separately
    # enabled relative lift is bounded even for sparse mark classes.
    logits = {k: math.log(BASE[k]) for k in options}
    posterior = None
    if use_prior:
        model = read('markings.json')
        posterior = grace_prior.predict(model, *context)
        for k in logits:
            lift = math.log(posterior[k]/model['frequency'][k])
            logits[k] += max(-.45, min(.45, .25*lift))
    rng = np.random.default_rng([player.seed, i, rank, 42005])
    family = max(logits, key=lambda k: logits[k]+rng.gumbel())
    log = player.log[-1]
    info = log['mr04'] = dict(family=family, context=context, rank=rank,
        options={k: len(v) for k,v in options.items()}, posterior=posterior,
        old=q['keys'], window=[player.a,player.b])
    if family == 'plain':
        log['entry14'] = 'plain'
        info['contacts'] = [events[q['j']][:3]]
        return events
    candidates = options[family]
    row, line = candidates[int(rng.integers(len(candidates)))]
    info.update(id=row['id'], quick=family == 'lean', contacts=[v[:3] for v in line])
    log.update(action='line', type='print', rank=rank, steps=row['steps'],
               keys=[v[2] for v in line], onsets=[v[0] for v in line],
               family=family, relation='printed')
    out = list(events)
    del out[q['j']]
    return out+line
