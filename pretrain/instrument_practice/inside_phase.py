"""Metrical coordinates shared by the written study and the optional bow trial."""
from math import log2
from opportunity import pulse

NAMES = ('constant', 'middle', 'quarters', 'thirds', 'where', 'length',
         'down', 'pulse', 'halfPulse', 'compoundThird', 'quarter', 'eighth', 'compound')


def design(length, start, meter, offset):
    """Length, starting position and candidate displacement in sixteenth notes."""
    if not 0 < offset < length:
        raise ValueError('Interior placement only')
    top, bottom = map(int, meter.split('/'))
    width = top * 16 // bottom
    unit = round(4 * pulse(meter))
    if width == 0 or unit == 0 or width*bottom != 16*top:
        raise ValueError('Unsupported written grid')
    beat = (start+offset) % width
    compound = top >= 6 and top % 3 == 0
    return [1., 2*offset == length, 4*offset % length == 0, 3*offset % length == 0,
            offset/length-.5, log2(length/4), beat == 0, beat % unit == 0,
            2*beat % unit == 0, compound and 3*beat % unit == 0,
            beat % 4 == 0, beat % 2 == 0, compound]


def score(weights, length, start, meter, offset):
    return sum(w*x for w,x in zip(weights, design(length,start,meter,offset),strict=True))
