"""Estimate a burst envelope from groups of alternating onset intervals in ms."""
from math import ceil, isfinite
from statistics import mean, median, quantiles


def shortest(gaps, width):
    return min(sum(gaps[i:i+width]) for i in range(len(gaps)-width+1))


def streak(gaps):
    """Number of consecutive returns faster than the original same-key rule."""
    count = longest = 0
    for a,b in zip(gaps,gaps[1:]):
        count = count+1 if a+b<145 else 0
        longest = max(count,longest)
    return longest


def estimate(recordings):
    """Each gesture contributes its shortest window once. Give clips equal weight."""
    if not recordings or any(not group for group in recordings):
        raise ValueError('Missing examples')
    for group in recordings:
        for gaps in group:
            if len(gaps)<2 or any(not isfinite(x) or x<=0 for x in gaps):
                raise ValueError('Expected positive onset intervals in ms')
    lower = []
    for k in range(1,7):
        per = [[shortest(g,k) for g in clip if len(g)>=k] for clip in recordings]
        if any(len(x)<2 for x in per):
            raise ValueError('Insufficient examples for the longer window')
        q = [quantiles(x,n=4,method='inclusive')[0] for x in per]
        lower.append(round(mean(q),2))
    tail = mean(median(sum(x[-2:]) for x in clip) for clip in recordings)
    pace = mean(median(median(x) for x in clip) for clip in recordings)
    run = max(streak(g) for clip in recordings for g in clip)
    # Short examples include expansive openings. Cap the per-step cost
    # at the typical pace, retaining the finger recovery floor.
    bounds = [min(ceil(v),ceil(pace*i)) for i,v in enumerate(lower,1)]
    bounds[1] = max(120,bounds[1])
    return dict(bounds=bounds,closing=tail,pace=pace,run=run), lower
