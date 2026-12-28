"""Let a fading third speak with the incoming fifth of the same written chord."""
from bisect import bisect_left
from contextlib import contextmanager
from contextvars import ContextVar
from functools import lru_cache, wraps
import json
from pathlib import Path
from unittest.mock import patch

import figure_support
import grips04
import play
import speaking
import voice15
from keybed import MS
from r034 import commit34


@lru_cache(maxsize=1)
def bank():
    raw = json.loads(Path(__file__).with_name('handoff_levels.json').read_bytes())
    return raw['seconds'], {int(m):curve for m,curve in raw['dB'].items()}


def level(key, age):
    times, curves = bank()
    t = age + .140
    j = bisect_left(times, t)
    if j == len(times):
        return -120.
    curve = curves[key]
    w = (t-times[j-1])/(times[j]-times[j-1])
    return curve[j-1] + w*(curve[j]-curve[j-1])


def reinforce(p, i, events, trial, offers):
    e, kb, row = p.env, p.kb, p.log[-1]
    s = e.sl[i]
    if (not i or e.organ or s.text not in ('_', '53') or s.part
            or row.get('action') != 'base' or row.get('prior') or row.get('simplified')
            or not kb.cad or i in kb.cad.starts or i in kb.cad.land
            or e.sl[i-1].cycle != s.cycle or e.sl[i-1].b != s.b or e.path[i-1] != e.path[i]
            or any(e.enter[j] or e.leave[j] or e.carry[j] for j in (i-1, i))
            or not figure_support.repeated(e, i)):
        return trial
    fresh = [(a,b,m,k) for a,b,m,h,k,_ in events if h == 'R']
    if len(fresh) != 1:
        return trial
    first, _, fifth, kind = fresh[0]
    if (kind not in ('place','spread') or fifth % 12 != s.degrees.get(5)
            or first < p.a or kb.sec(first-p.a) > .14):
        return trial
    held = {n['m']:n for n in p.held if n['u'] > p.a}
    if len(held) != 2 or set(held) | {fifth} != set(e.path[i]):
        return trial
    third = next((m for m in held if m % 12 == s.degrees.get(3)), None)
    pivot = next((m for m in held if m % 12 == s.b % 12), None)
    if third is None or pivot is None or not {third, fifth, s.b} <= bank()[1].keys():
        return trial
    # Release no earlier than the current boundary. A late fifth and its
    # third share a single attack. Leave any planned interior return intact.
    # The keybed needs at least 49 ms to clear the key. Keep the
    # attack inside both the breath detector (56 ms) and the hand (60 ms).
    on = max(first, p.a + kb.ticks(.055))
    up = max(p.a, on - kb.ticks(.076))
    n = held[third]
    if (n['kind'] not in ('place','spread') or n['a'] >= p.a
            or commit34.promises(p.log).get((n['a'],third),0) > p.a
            or kb.sec(n['u']-on) < .42 or kb.sec(held[pivot]['u']-on) < .14
            or not any(a == p.a and m == s.b and h == 'L' and b > on + kb.ticks(.14)
                       for a,b,m,h,_,_ in trial)
            or not any(a == first and m == fifth and b > on + kb.ticks(.14)
                       for a,b,m,h,_,_ in trial)):
        return trial
    age = (kb.abs(on)-n['onset']) / (1000*MS)
    floor = min(level(s.b, kb.sec(on-p.a)), level(fifth, kb.sec(on-first)))
    if age < .50 or floor < -55 or level(third, age) >= floor-12:
        return trial
    offers.add((n['a'], third, up, on, n['u']))
    if probing.get():
        return trial
    old = n.copy()
    accepted = False
    try:
        n.update(u=up, off=kb.abs(up))
        if up == p.a:
            n['through'] = s.event-1
        proposal = trial + [(on, old['u'], third, 'R', 'place', True)]
        if not grips04.feasible(p, i, proposal):
            return trial
        row['speaking']['contacts'].insert(0, (on,third))
        accepted = True
        return proposal
    finally:
        if not accepted:
            n.clear()
            n.update(old)


enabled = ContextVar('practice_handoff', default=False)
probing = ContextVar('probe_handoff', default=False)


@contextmanager
def policy(c, amount):
    token = enabled.set(0 < amount <= 1 and c.get('instrument','harpsichord') == 'harpsichord'
                        and not c.get('bass') and not c.get('continuation'))
    try:
        yield
    finally:
        enabled.reset(token)


def preserves(base, trial, offers):
    """Accept only the nominated splits, including the original finger on each return."""
    if any(base[k] != trial[k] for k in ('bass', 'seed', 'structure', 'registration')):
        return False
    if [e['mpb'] for e in base['trajectory']] != [e['mpb'] for e in trial['trajectory']]:
        return False
    def index(plan):
        return {(f['tick'], f['pitch'], f['hand']): f for f in plan['fingering']['assignments']}
    old, new = index(base), index(trial)
    if (len(old) != len(base['fingering']['assignments'])
            or len(new) != len(trial['fingering']['assignments'])
            or not old.keys() < new.keys()):
        return False
    extras = new.keys() - old.keys()
    for key, before in old.items():
        after = new[key]
        if before == after:
            continue
        t, m, hand = key
        if hand != 'R' or 'transfer' in before or after != dict(before, end=after['end']):
            return False
        following = next(((a,m,h) for a,k,h in extras if k == m and h == hand
                          and (t,m,after['end'],a,before['end']) in offers), None)
        if following is None or new[following] != dict(before, tick=following[0]):
            return False
        extras.remove(following)
    return not extras


def guarded(native):
    """Within the practice worker only. Both complete hands use the same native reader."""
    if getattr(native, '_handoff', False):
        return native

    @wraps(native)
    def read(*args, **kwargs):
        if not enabled.get():
            return native(*args, **kwargs)
        # Under the speaking lock, look for a real opportunity on the original
        # performance. With none there is no second solve.
        ordinary = speaking.renew
        offers = set()
        def respond(p, i, events, intensity):
            trial = ordinary(p, i, events, intensity)
            return reinforce(p, i, events, trial, offers) if trial is not None else None

        with patch.object(speaking, 'renew', respond):
            token = probing.set(True)
            try:
                base = native(*args, **kwargs)
            finally:
                probing.reset(token)
            if not offers:
                return base
            # Match the original clock before the first new finger is planned.
            # Keep the real observation and learned feedback from every contact.
            clock = [int(e['mpb']) for e in base['trajectory']]
            perform = play.perform
            def matched(*a, **kw):
                if kw.get('clock33') is None:
                    kw['clock33'] = clock
                return perform(*a, **kw)

            requested = offers.copy()
            offers.clear()
            with patch.object(play, 'perform', matched):
                try:
                    trial = native(*args, **kwargs)
                # These are the bridge's expected retry signals. A valid first
                # reading must not advance the seed if the optional hand fails.
                except (ValueError, AssertionError, IndexError, KeyError, RuntimeError, voice15.Blocked):
                    return base
            return trial if preserves(base, trial, requested & offers) else base
    read._handoff = True
    return read
