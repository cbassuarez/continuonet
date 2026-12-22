"""Plan the end of a cadential shake from its destination. No attack is borrowed."""
import numpy as np


def ending(keys, start, stop, destination, second, ticks, model, seed, budget):
    """The first principal is already placed. The resolution belongs to the next grip.

    Return the proposed onset ticks inside this figure only. One interval to
    the next figure is included in the timing calculation, then left to the
    keyboard to play. A stationary principal cannot serve as its own resolution.
    """
    import micro
    if (len(keys)<3 or keys[0]!=keys[-1] or keys[1]!=destination or
            abs(destination-keys[0])!=1 or micro.pivot(keys) is not None):
        return
    moving=keys[1:]+[destination]
    n=len(moving)-1
    # Preserve the duration of the moving part when its tempo is feasible.
    unit=min(.163,max(.093,budget/n))
    if second(stop-start) < n*unit+.24:return
    gaps=micro.redistribute(model,moving,[unit]*n,np.random.default_rng(seed),high=.205)
    times=[start]+[stop-ticks(sum(gaps[k:])) for k in range(n)]
    # Verify the reset into the new note as well as the preceding alternations.
    ts=times+[stop]
    if any(second(z-x)<.150 for x,z in zip(ts,ts[2:])):return
    if any(second(z-x)<.070 for x,z in zip(ts,ts[1:])):return
    return times
