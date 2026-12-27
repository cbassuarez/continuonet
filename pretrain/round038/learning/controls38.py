"""Offline comparison only. Never needed in the reader."""
from functools import lru_cache
from pathlib import Path
import json
import math
if __package__:
    from . import rank38 as rank
else:
    import rank38 as rank

@lru_cache(None)
def load():
    return json.loads(Path(__file__).with_name('controls38.json').read_bytes())

def scores(x,role,direction):
    v=load()
    def prob(model,names):
        bias,*weights=v[model]
        z=bias+math.fsum(x[k]*w for k,w in zip(names,weights,strict=True))
        return 1/(1+math.exp(-z))
    return dict(pooled=v['pooled'],route=v['route'][str((role,direction))],
                hand_rule=v['hand_rule'][x['available']],free=x['available'],
                no_fingers=prob('no_fingers',rank.PLAIN),shuffled=prob('shuffled',rank.FEATURES),
                float=rank.score(x,False),byte=rank.score(x,True))

def predict(p,g,role,direction,proposed):
    return scores(rank.features(p['fingering']['assignments'],g.t,g.z,role,direction,proposed),role,direction)
