"""Ask whether one low key will run out before the next permissible beat."""
from bisect import bisect_left
from functools import lru_cache
import json
from pathlib import Path

import exchange_levels as room

TIMES = room.REFERENCE+(7500,10000,12000)


@lru_cache(maxsize=1)
def keys():
    long = json.loads(Path(__file__).with_suffix('.json').read_bytes())['keys']
    return {int(m):dict(k, **{d:v for d,v in long[m].items() if d!='down'},
                        down=k['down']+long[m]['down'])
            for m,k in room.calibration()['keys'].items()}


def power(m,age,duration):
    if age<0 or age>duration+.7:
        return 0.
    key = keys()[m]
    if age<duration:
        if age>12:
            return 0.
        value = room.held(key,1000*age)
    else:
        length = min(12000,max(375,duration*1000))
        offset = (age-duration)*1000
        j = bisect_left(TIMES,length)
        hi = TIMES[j]
        value = room.sample(key[str(hi)],offset)
        if length<hi:
            lo = TIMES[j-1]
            value += (room.sample(key[str(lo)],offset)-value)*(hi-length)/(hi-lo)
    return 10**(value/10)


def due(m,start,end):
    """Cover at least half of the remaining measured interval by time."""
    key = keys()[m]
    limit = min(end,5.)
    threshold = room.held(key,100)-15
    if limit<=start:
        return False
    t = start
    depleted = 0.
    while t<limit:
        dt = min(.025,limit-t)
        if room.held(key,1000*(t+dt/2))<=threshold:
            depleted += dt
        t += dt
    return 2*depleted>=limit-start
