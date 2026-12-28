"""Keep the written pedal. Renew the intervals that distinguish its chord."""
from contextlib import contextmanager
from random import Random
from unittest.mock import patch

import keybed
import pedal
import pedal_improv
import speaking
from keybed import MS
from r034 import commit34
from r117 import renew117


def repeated(env, i):
    """Leave the entire bass run alone when any of its figures changes."""
    s = env.sl[i]
    if s.part or s.text not in ('_', '53', '6', '63'):
        return False
    neighbour = False
    for direction in (-1, 1):
        j = i + direction
        while 0 <= j < len(env.sl):
            t = env.sl[j]
            if t.cycle != s.cycle or t.b != s.b:
                break
            if t.part or t.text != s.text or t.bass != s.bass or t.pcs != s.pcs:
                return False
            neighbour = True
            j += direction
    return neighbour


def outline(p, i, proposal):
    """Share the existing rhythm between chord members before the hand trial."""
    if not proposal or not repeated(p.env, i):
        return proposal
    contacts, held, taps = proposal
    s, kb = p.env.sl[i], p.kb
    life = renew117.levels()
    # A new association of finger and time is safe only on a free triad.
    # Leave ties, obligatory entries, preparations and resolutions to the reader.
    if (len(contacts) != 3 or {m % 12 for m in contacts} != set(s.pcs)
            or p.env.enter[i] or p.env.leave[i] or p.env.carry[i]
            or p.log[-1].get('prior')):
        return proposal
    promises = commit34.promises(p.log)
    if any(m not in life or promises.get((a, m), 0) > p.a
           for m, (a, _, _, _) in contacts.items()):
        return proposal
    tone = s.degrees[3]
    other = s.degrees.get(6, s.degrees.get(5))
    if other is None:
        return proposal
    rng = Random(f'intervals/{p.env.seed}/{i}')
    last = {m: on for m, (_, _, on, _) in contacts.items()}
    # A chord is not a sequence in pitch order. Counting it that way can
    # penalize exactly the missing note as a supposed repeated arpeggio.
    attacks = [(n['onset'], n['m']) for n in kb.notes[-12:] if n['hand'] == 'R']
    attacks.extend((on, m) for m, on in last.items() if m not in held)
    groups = []
    for at, key in sorted(attacks):
        if not groups or at - groups[-1][0] >= 60 * MS:
            groups.append((at, set()))
        groups[-1][1].add(key)
    history = [next(iter(keys)) if len(keys) == 1 else None for _, keys in groups[-5:]]
    previous = groups[-1][1] if groups else set()
    result = []
    for j, (t, _, gap) in enumerate(taps):
        now = kb.abs(t)
        age = {m: (now - a) / MS for m, a in last.items()}
        quick = j and kb.sec(t - taps[j-1][0]) < .22
        follows = j+1 < len(taps) and kb.sec(taps[j+1][0] - t) < .22
        available = [m for m, (a, b, _, _) in sorted(contacts.items())
                     if age[m] >= max(500, life[m] * .21) and kb.sec(b-t) >= .22
                     and a <= t-gap and (m not in held or kb.sec(t-p.a) >= .18)]
        if not available:
            continue

        # A late strike on the low fifth can displace the perceived bass.
        # Early in the bass favour its partners. As it fades, renew its
        # octave with the third and let the fifth sound through.
        elapsed = kb.sec(t-kb.start) * 1000
        late = elapsed > .40 * life.get(s.b, 4000)
        fresh = elapsed < .21 * life.get(s.b, 4000)
        octave = next((m for m in contacts if m % 12 == s.b % 12), None)
        def value(m):
            if m == octave:
                base = .96 if late else .48
            elif m % 12 == tone:
                base = 1.67
            else:
                base = .44 if late and m < s.b+12 else 1.32
            if history and history[-1] == m:
                base *= .13
            if (len(history) >= 5 and None not in history and
                    history[-5:-3] == history[-2:] and history[-3] == m):
                base *= .08
            return base * (age[m] / life[m]) * rng.uniform(.74, 1.26)

        first = max(available, key=value)
        group = [first]
        # Pair two fading intervals around one finger that stays put.
        # A roll already proposed gets its own two strokes.
        if not quick and not follows:
            pair = [m for m in available if m != first and {first, m} != previous
                    and age[m] > life[m] * (.33 if fresh and m % 12 == tone else .52)
                    and not (fresh and m == octave and first % 12 == other)
                    and not (late and m < s.b+12 and m % 12 == other and first != octave)]
            if late and first % 12 == other and octave in available:
                group.append(octave)
            elif pair:
                group.append(max(pair, key=value))
        if not any(m not in group and a <= t-gap and b > t and last[m] <= kb.abs(t-gap)
                   for m, (a, b, _, _) in contacts.items()):
            continue
        for m in group:
            result.append((t, m, gap))
            last[m] = now
        previous = set(group)
        history = (history + group)[-5:] if len(group) == 1 else []
    return (contacts, held, result) if result else proposal


@contextmanager
def policy(c, amount):
    """Called under the speaking policy's reader lock, after caller masks."""
    if not 0 < amount <= 1 or c.get('bass'):
        yield
        return
    support = pedal.support
    plan = speaking.plan

    @contextmanager
    def prepare(config):
        commit = keybed.Bed.commit
        with support(config) as occupied:
            ordinary = keybed.Bed.commit

            def place(kb, events, i, end):
                # The opening policy shortens one key to make the next bass
                # playable. When the fingers already move inside this chord
                # that extra cut would invalidate the entire proposed hand.
                if getattr(kb.right, 'speaking', None) and repeated(kb.right.env, i):
                    keys = [m for _, _, m, h, _, _ in events if h == 'R']
                    if len(keys) != len(set(keys)):
                        return commit(kb, events, i, end)
                return ordinary(kb, events, i, end)

            with patch.object(keybed.Bed, 'commit', place):
                yield occupied

    def voice(p, i, events, intensity):
        return outline(p, i, plan(p, i, events, intensity))

    # Keep the original bass and figure text through voicing, hand checking,
    # recording and history. Ornament amount never grants a new harmony.
    with patch.object(pedal_improv, 'propose', lambda config: None), \
         patch.object(pedal, 'support', prepare), patch.object(speaking, 'plan', voice):
        yield
