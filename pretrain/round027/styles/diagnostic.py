"""Read-only diagnostics for two explicitly named movement types. No registration in the player."""
from functools import lru_cache
from math import exp
from pathlib import Path
import json


@lru_cache(1)
def coefficients():
    return tuple(json.loads(Path(__file__).with_name('results.json').read_bytes())['forecast']['fitted']['interaction'])


def estimate(title,beat,previous_attacks=None,*,multiple=False,meter='3/4'):
    """Chance a fresh written upper attack lasts cleanly beyond the next beat.

    The beat is one-based. previous_attacks counts distinct fresh onsets in
    the previous complete bar, or is None at a boundary or after a broken bar.
    Call only at a fresh attack in a complete bar. Do not gate sound with this score.
    """
    if title not in ('sarabande','minuet') or meter!='3/4' or type(beat)!=int or beat not in (1,2):
        raise ValueError('Expected sarabande or minuet, beat 1 or 2, in 3/4')
    if type(multiple)!=bool or (previous_attacks is not None and
            (type(previous_attacks)!=int or previous_attacks<0)):
        raise ValueError('Invalid previous bar or anchor')
    prev=-1 if previous_attacks is None else int(previous_attacks>3)+int(previous_attacks>6)
    t=1 if title=='sarabande' else -1
    b=2*beat-3
    inputs=(1,b,prev==0,prev==1,prev==2,multiple,t,t*b)
    z=sum(w*x for w,x in zip(coefficients(),inputs,strict=True))
    return 1/(1+exp(-z))
