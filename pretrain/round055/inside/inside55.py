"""Recognize the final tonic following a literal written seventh within a statement."""
from math import isclose


def closes(key,slots,i):
    """Only used inside ground28.written's existing minor-key 763/853 gates."""
    if i+2>=len(slots):
        return False
    a,b,c=slots[i:i+3]
    if not all(s.get('bass') for s in (a,b,c)):
        return False
    if i+3<len(slots):
        later=slots[i+3]
        if later['local']!=0 or later['cycle']!=c['cycle']+1:
            return False
    if (c['cycle']!=b['cycle'] or c['event']!=b['event']+1 or c['local']!=b['local']+1 or
            c['part'] or c['role'] not in ('_','53') or c['b']-b['b'] not in (-7,5) or
            c['bass'][0]!=key[0] or not isclose(b['t']+b['d'],c['t'],abs_tol=1e-7) or
            not isclose(a['t']+a['d'],b['t'],abs_tol=1e-7)):
        return False
    home=('C D EF G A B'.index(key[0])+key.count('#')-key.count('b'))%12
    return c['b']%12==home and {(m-home)%12 for m in c['pcs']} in ({0,3,7},{0,4,7})
