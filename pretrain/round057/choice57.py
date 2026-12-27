"""A conditional rhythm draw in the existing optimizer. No extra random numbers."""
import numpy as np
import meter12

def mix(z,category,forecast):
    z=np.asarray(z,float)
    legal=z>-1.e4
    classes=np.unique(category[legal])
    if len(classes)<2:return np.zeros_like(z)
    probability=forecast[classes]
    probability=probability/probability.sum()
    # Compute the original mass stably, including rare but feasible choices.
    def logsum(v):
        peak=np.max(v)
        return peak+np.log(np.exp(v-peak).sum())
    total=logsum(z[legal])
    delta=np.zeros_like(z)
    for label,mass in zip(classes,probability):
        where=(category==label)&legal
        relative=logsum(z[where])-total
        delta[where]=np.logaddexp(0.,np.log(mass)-relative)-np.log(2.)
    return delta

def adjust(player,base,x,candidates,forecast):
    z=np.asarray(base)+np.asarray(x)@player.w12
    if 11 in getattr(player,'X13',{}):
        z=z+np.asarray(player.X13[11])@player.theta13
    classes=np.array([meter12.NAMES.index(c['beat'][0]) for c in candidates])
    return np.asarray(base)+mix(z,classes,forecast)
