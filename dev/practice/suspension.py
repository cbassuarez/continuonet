"""Research proposal. Keep the whole opening suspension inside the entrance search."""
from contextlib import contextmanager
from unittest.mock import patch

import voices
from r029 import join29


@contextmanager
def entrance(evidence=None):
    # The caller already holds the shared reader lock when planning a strain.
    native = join29.layout

    def plan(player, prior, protect):
        e = player.env
        try:
            return native(player, prior, protect)
        except ValueError as err:
            if str(err) != 'No compatible entrance grip' or len(e.sl) < 3:
                raise
            if e.sl[1].event != e.sl[2].event or not voices.targets(e.sl[1], e.sl[2]):
                raise
            # The old left hand, the closing grip of the previous strain and
            # the first real bass event of this strain are still binding.
            layers, edges, _ = e.graph
            original = e.path
            fixed = layers[3].index(original[3]) if len(original)>3 else None
            alternatives = []
            for n, candidate in enumerate(layers[2]):
                if candidate == original[2] or (fixed is not None and edges[2][n, fixed] <= 0):
                    continue
                distance = sum(abs(m-k) for m,k in zip(candidate, original[2], strict=True))
                alternatives.append((distance,candidate))
            for _, candidate in sorted(alternatives):
                e.path = original[:2] + [candidate] + original[3:]
                try:
                    native(player, prior, protect)
                except ValueError as trial:
                    e.path = original
                    if str(trial) != 'No compatible entrance grip':
                        raise
                except BaseException:
                    e.path = original
                    raise
                else:
                    if evidence is not None:
                        evidence.append(dict(prior=prior['last']['grip'], old=original[:4], new=e.path[:4],
                            motion=[m for m in e.cp['required_motion'] if m[1]==2],
                            suffixUnchanged=e.path[3:]==original[3:]))
                    return
            raise

    with patch.object(join29, 'layout', plan):
        yield
