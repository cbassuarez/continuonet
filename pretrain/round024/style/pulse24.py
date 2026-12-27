"""Score-only preference for a single attack or gap in a simple triple bar.

No tempo, title inference, played timing, MIDI extraction or player dependency.
A proposal is a binary occupancy on each of three pulses. For an attack model
count exact pulse positions. For an inside model count later subdivisions.
"""
import math


def exception(bits):
    if len(bits)!=3 or any(b not in (0,1) for b in bits):
        raise ValueError('Use three binary pulse occupancies')
    count = sum(bits)
    if count in (1,2):
        return str(count),bits.index(int(count==1))


def preference(tables,style,kind,bits):
    """Log likelihood ratio of a proposed location against equal-title mixture."""
    if style not in tables or kind not in ('pulse','inside'):
        return
    target = exception(bits)
    if target is None:
        return
    stratum,index = target
    prediction = tables[style][kind][stratum]
    prior = sum(t[kind][stratum][index] for t in tables.values())/len(tables)
    return math.log(prediction[index]/prior)
