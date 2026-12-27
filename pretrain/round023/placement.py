"""Assign opportunities over the complete written bass, ahead of physical projection."""
from dataclasses import asdict
from fractions import Fraction
from math import log, log1p
import numpy as np

import decisions
from .practice.practice23 import predict


def allocate(text, bass, config, amount, light, omit, distribution):
    if distribution not in ('lottery','ranked'):
        raise ValueError('Unknown placement control')
    if not 0 <= amount <= 1:
        raise ValueError('Invalid ornament amount')
    meter = config.get('meter',3)
    quarters = float(Fraction(meter)*4) if isinstance(meter,str) and '/' in meter else meter
    passes = config.get('passes',1)
    if type(passes) is not int or passes < 1:
        raise ValueError('Use positive passes')
    src, slots, _, markers, _ = decisions.written(text,config.get('key','C'),quarters,bass,
                                                 passes,config.get('finish'))
    each = len(src['slots'])
    body = each * len(markers)
    mandatory = set(omit)
    optional = set(light or ())
    if (any(type(i) is not int or not 0 <= i < each+len(slots)-body for i in optional)
        or any(type(i) is not int or not 0 <= i < len(slots) for i in mandatory)):
        raise ValueError('Unknown ornament position')
    positions = range(len(slots))
    mandatory.update(i for i in positions if (i%each if i<body else each+i-body) in optional)
    draw = np.random.default_rng([config['seed'],5]).random(len(slots))
    available = [i for i in positions if i not in mandatory]
    original = {i for i in available if draw[i] < amount}
    count = len(original)
    chosen = original
    if distribution == 'ranked' and 0 < count < len(available):
        scores = predict([asdict(s) for s in slots],meter,config.get('bpm',78))
        def value(i):
            x = draw[i]
            return scores[i] + log1p(-x) - log(x) if x else float('inf')
        chosen = set(sorted(available, key=lambda i:(-value(i),i))[:count])
    return [i for i in positions if i not in chosen], dict(
        distribution=distribution, slots=len(slots), fixed=sorted(mandatory), budget=count,
        added=sorted(chosen-original), removed=sorted(original-chosen))
