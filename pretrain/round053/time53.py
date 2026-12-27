"""Portable log2 for the two continuous observations of a closed interval."""
from math import frexp,isfinite,ldexp

BITS=36
_UNIT=1<<128

def logtime(x):
    # frexp is an exact binary decomposition. Represent the mantissa in
    # [1,2) with 128 fractional bits. Each squaring extracts one bit of
    # log2. A last guard bit rounds to a shared binary fraction.
    if not isfinite(x) or x<=0:
        raise ValueError('Expected a positive finite clock ratio')
    fraction,exponent=frexp(x)
    u=int(ldexp(fraction,129))
    if u==_UNIT:
        return float(exponent-1)
    out=0
    for _ in range(BITS+1):
        u=(u*u)>>128
        out <<= 1
        if u>=2*_UNIT:
            u >>= 1
            out += 1
    return (exponent-1)+((out+1)>>1)/(1<<BITS)

def quarters(d):
    return min(3.,max(-3.,logtime(d)))
