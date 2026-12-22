"""Used only in a private player copy, in one process per arm."""
from functools import lru_cache

import numpy as np
import micro

ARM = 'baseline'


@lru_cache(1)
def model():
    return micro.read()


def center(old, width, position, meter, bpm, keys):
    if ARM != 'pairs' or meter != 4 or width not in (1., .5):
        return old
    # Avoid changing an isolated bite or the last note before a rest.
    if len(keys)<3 or len(set(keys)) != 3:
        return old
    return micro.split(model(), width, position % meter, bpm, keys)


def moving(gaps, keys, player, slot, rank):
    if (ARM != 'ornaments' or player.without_time or slot in player.level
        or not player.profile20 or player.clock == 'off'
        or player.kb.memory.feel == 'straight' or micro.pivot(keys) == -1):
        return gaps
    rng = np.random.default_rng([player.seed,slot,rank,122201])
    return micro.redistribute(model(),keys,gaps,rng,high=.210)


def branch(player, slot, rank, keys, ticks, prefix):
    # A through-running tail is not part of an oscillation. A return via
    # the opposite neighbor is, and can receive its own pivot timing.
    n = len(keys) if micro.pivot(keys) != -1 else prefix
    kb = player.kb
    old = [kb.sec(b-a) for a,b in zip(ticks,ticks[1:n])]
    gaps = moving(old, keys[:n], player, slot, rank)
    if gaps == old:
        return ticks
    out = ticks.copy()
    for j in range(1,n-1):
        out[j] = out[0]+kb.ticks(sum(gaps[:j]))
    assert out[0]==ticks[0] and out[n-1:]==ticks[n-1:]
    return out
