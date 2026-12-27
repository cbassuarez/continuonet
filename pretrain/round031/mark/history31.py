"""Prior written signs only. A forecast is not a prescription for an ornament."""
import math


def forecast(model, features, count=0, exposure=0.0):
    if type(count)!=int or count<0 or not math.isfinite(exposure) or exposure<0:
        raise ValueError('invalid prior')
    scale=model.get('scale',1.)
    z=model['bias']+scale*math.fsum(features[k]*w for k,w in model['slopes'].items())
    hazard=max(0,z)+math.log1p(math.exp(-abs(z)))
    a=model['alpha']
    p=-math.expm1(-(a+count)*math.log1p(hazard/(a+exposure)))
    return p,hazard
