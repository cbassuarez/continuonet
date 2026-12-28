"""Group-level fit for private, manually reviewed development lassos."""
from collections import Counter
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gesture as g


def estimate(observations):
    """One (performance, grade, feature vector, directed aspects) per disjoint group.

    Use only issued notes at the selected indices. Use a single average feature
    vector when a transition crosses native reads. Directions are costs to
    reduce, even if the whole passage was liked. No text or IDs are exported.
    """
    data = list(observations)
    if not data:
        raise ValueError('Empty listening set')
    for _, grade, vector, aspects in data:
        if grade not in ('good', 'bad'):
            raise ValueError('A single explicit judgment is required')
        if len(vector) != len(g.AXES) or not np.isfinite(vector).all():
            raise ValueError('Invalid features')
        if len(set(aspects)) != len(aspects) or not set(aspects) <= set(g.AXES):
            raise ValueError('Unknown or repeated direction')
    # One Bernoulli observation per group. Balance total leverage by performance.
    # Weight the mentioned dimensions together as ONE auxiliary aspect per group.
    # Criticizing trill spacing in an approved phrase leaves its approval intact.
    d0 = len(g.AXES)
    X = np.asarray([x for _, _, x, _ in data], dtype=float)
    y = np.array([1. if grade == 'bad' else -1. for _, grade, _, _ in data])
    count = Counter(name for name, *_ in data)
    wt = np.array([1 / count[name] for name, *_ in data])
    wt /= wt.mean()
    target = np.zeros_like(X)
    for i, (_, _, _, keys) in enumerate(data):
        for k in keys:
            target[i, g.AXES.index(k)] = 1 / len(keys)
    # A ridge prior on common and local slopes, no fitted seed/take intercept.
    # Local deviations exist only on comment dimensions. Text describes the
    # direction of a cost, not the preferred amount or a winning performance.
    w = np.zeros(d0)
    v = np.zeros_like(X)
    intercept = 0.
    for _ in range(1200):
        pred = (X * (w + v)).sum(1) + intercept
        err = -wt * y / (1 + np.exp(y * pred))
        direction = (target * (v + w)).sum(1)
        der = (err[:, None] * X
               - 1.65 * wt[:, None] * target / (1 + np.exp(direction))[:, None])
        grad = der.sum(0) + 4 * w
        local = der * (target > 0) + .7 * v
        w -= .021 * grad
        v -= .021 * local
        intercept -= .021 * (err.sum() + .3 * intercept)
    return w, v, intercept
