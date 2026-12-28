"""Keep a verified performance's gesture and touch choices on an optional reread.

The caller supplies the matching clock33 and checks the resulting complete
performance. The reader still predicts from, and records, the actual keys.
"""
from contextlib import contextmanager
from contextvars import ContextVar
from unittest.mock import patch

import pedal_improv
import play
import reader
from r071 import respond71


_active = ContextVar('practice_intents', default=None)
_identity = ('seed', 'instrument', 'expanded', 'key', 'meter', 'time_signature', 'bpm')


def _source(base):
    trace = base['round024']
    rows = base['trajectory']
    if (not pedal_improv.KEYBOARD.get() or base['instrument'] != 'harpsichord'
            or base['history'] != 'played' or 'join29' in trace
            or trace['seed'] != base['seed'] or not rows or len(rows) != len(base['bass'])):
        raise ValueError('Expected a complete harpsichord reading')
    reader.verified24(base)  # Binds trajectory, assignments and the emitted MIDI.
    return (tuple(base.get(k) for k in _identity),
            tuple((m, q, d) for m, q, d, _ in base['bass']),
            tuple(r['mpb'] for r in rows),
            tuple((r['action'], r['mode']) for r in rows))


@contextmanager
def policy(base):
    """Use inside the optional solve's refusal guard, after the original read."""
    with reader._LOCK:
        source = _source(base)
        current = _active.get()
        if current is not None:
            if current != source:
                raise ValueError('Conflicting gesture plans')
            yield
            return
        identity, bass, clock, intents = source
        ordinary = play.run
        previous = respond71.anchor

        def anchor(k):
            # play first asks memory42. Give the other native anchor priority too.
            fixed = previous(k)
            if fixed is not None or _active.get() is not source:
                return fixed
            return intents[k]

        def run(env, seed, *args, **kwargs):
            if _active.get() is not source:
                return ordinary(env, seed, *args, **kwargs)
            if (seed != identity[0] or tuple(env.tag.get(k) for k in _identity) != identity
                    or tuple((e['b'], e['on'], e['d']) for e in env.score) != bass
                    or env.clock33 is None or tuple(env.clock33) != clock
                    or kwargs.get('history', 'played') != 'played'
                    or not kwargs.get('detail') or not pedal_improv.KEYBOARD.get()):
                raise ValueError('Expected the same score, seed and clock')
            with patch.object(respond71, 'anchor', anchor):
                return ordinary(env, seed, *args, **kwargs)

        token = _active.set(source)
        try:
            with patch.object(play, 'run', run):
                yield
        finally:
            _active.reset(token)
