"""Exact common-Gumbel winner probabilities with natural logits, no sampling."""
from math import ceil, exp, expm1, fsum, isfinite, log1p


def _softmax(z):
    m=max(z)
    w=[exp(v-m) for v in z]
    s=fsum(w)
    return tuple(v/s for v in w)


def coupled(before,after):
    """Compare argmax(logits + g) with the identical unit-scale Gumbel vector g.

    'stay' gives unconditional diagonal masses. 'leave' and 'enter' give
    one-sided switching marginals per option. 'switch' gives their total.
    Inputs must have the same positive length and finite logit differences.
    """
    x,y=[tuple(map(float,row)) for row in (before,after)]
    if (not x or len(x)!=len(y) or
        not all(isfinite(max(row)-min(row)) and all(map(isfinite,row)) for row in (x,y))):
        raise ValueError('Expected equal nonempty arrays with finite logit ranges')
    p,q=_softmax(x),_softmax(y)
    stay=[]
    leave=[]
    enter=[]
    for i in range(len(x)):
        a=[v-x[i] for v in x]
        b=[v-y[i] for v in y]
        # If exp(-g_i)=t, the joint winner i requires exp(-g_j) >=
        # t*exp(max(a_j,b_j)) for every j. Integrating t gives weight i.
        w=_softmax([max(u,v) for u,v in zip(a,b)])
        stay.append(w[i])
        # Evaluate p_i - stay_i directly as a weighted relative difference.
        # This avoids subtracting almost equal probabilities for small edits.
        leave.append(p[i]*fsum(-s*expm1(u-v) for s,u,v in zip(w,a,b) if u<v))
        enter.append(q[i]*fsum(-s*expm1(v-u) for s,u,v in zip(w,a,b) if v<u))
    return dict(before=p,after=q,stay=tuple(stay),leave=tuple(leave),enter=tuple(enter),
                switch=min(1.,fsum(leave)))


def switch_probability(before,after):
    return coupled(before,after)['switch']


def tilted(logits,correction):
    """Return R027 head 1 logits for free, plain and ornament."""
    free,plain,ornament=logits
    return free,plain-correction/2,ornament+correction/2


def chance(probabilities):
    """Chance of at least one switch assuming independent sites across rows."""
    p=tuple(probabilities)
    if not all(0<=v<=1 for v in p):
        raise ValueError('Expected probabilities')
    return 1. if 1. in p else -expm1(fsum(log1p(-v) for v in p))


def needed(probability,goal):
    """Number of equal-rate independent sites for a given detection chance."""
    if not 0<=probability<=1 or not 0<goal<1:
        raise ValueError('Invalid switch rate or goal')
    if probability==0:
        return None
    if probability==1:
        return 1
    return ceil(log1p(-goal)/log1p(-probability))
