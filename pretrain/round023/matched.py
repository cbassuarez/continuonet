"""Private R023 study. Use one call per context in an isolated single-threaded worker.

voice15.conduct can solve the whole score repeatedly while finding continuous
fingering. Its rejected attempts can have different tempo curves. Forcing the
accepted curve on those earlier attempts changes the solver's repair decisions,
even in a comparison of the very same omission mask.
"""
from collections import defaultdict
from contextlib import contextmanager
from unittest.mock import patch


def _clock(trajectory):
    return tuple(int(row['mpb']) for row in trajectory)


def reference(cfg):
    """Return the unaltered performance and the ordered clocks of its native solves."""
    import play, reader
    run = play._run
    clocks = []

    def record(*args, **kwargs):
        # A partial attempt has no full curve. Leave a marker so control can
        # decline the comparison instead of shifting all later attempt numbers.
        clocks.append(None)
        result = run(*args, **kwargs)
        clocks[-1] = _clock(result[3])
        return result

    with patch.object(play, '_run', record):
        base = reader.chains(**cfg)
    return base, tuple(clocks)


@contextmanager
def control(base, clocks):
    """Replay clock j on solve j. Prescribe the accepted left hand before commitment.

    Extra solves use the last curve. If the ranked arm finishes earlier it must
    still produce the accepted reference clock exactly. Neither arm receives
    the other's right-hand decisions, denied slots, fingerings or repair orders.
    The yielded list records zero-based curve indices. The caller also compares
    decoded MIDI, registration, written structure and the unchanged prefix.
    """
    import play, grips04
    expected = _clock(base['trajectory'])
    if not clocks or any(c is None or len(c) != len(expected) for c in clocks):
        raise AssertionError('incomplete reference clock')
    if clocks[-1] != expected:
        raise AssertionError('final reference solve differs from returned clock')

    left = defaultdict(list)
    for n in base['actions']:
        if n['hand'] == 'L':
            left[n['i']].append((round(n['on'] * 960), round(n['end'] * 960),
                                 n['m'], 'L', n['kind'], True))

    run, choose = play._run, grips04.choose
    used = []
    actual = None

    def replay(env, *args, **kwargs):
        nonlocal actual
        index = min(len(used), len(clocks) - 1)
        used.append(index)
        actual = None
        prior = env.clock33
        if prior is not None and tuple(prior) != clocks[index]:
            raise AssertionError('conflicting prescribed clock')
        env.clock33 = clocks[index]
        try:
            result = run(env, *args, **kwargs)
            actual = _clock(result[3])
            if actual != clocks[index]:
                raise AssertionError('attempt clock differs from prescribed clock')
            return result
        finally:
            env.clock33 = prior

    def propose(player, i, events, quiet):
        planned = choose(player, i, events, quiet)
        return [e for e in planned if e[3] != 'L'] + left[i]

    with patch.object(play, '_run', replay), patch.object(grips04, 'choose', propose):
        yield used
    if actual != expected:
        raise AssertionError('tempo differs from accepted reference after %d solves' % len(used))
