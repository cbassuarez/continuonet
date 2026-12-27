"""One bar clock for proposals, performed attacks and corrections to the hearing."""
from functools import lru_cache
from pathlib import Path
import json
import numpy as np

def grouped(tag):
    pair=tag.get('time_signature')
    if isinstance(pair,str):pair=pair.split('/')
    return bool(pair and tuple(map(int,pair)) in ((6,8),(9,8),(12,8)))

def width(tag):
    if grouped(tag):return 1440
    import meter12
    return round(960*meter12.pulse(tag['meter']))

def features(j,period,history):
    x=[1.,period==2,period==3,period==4,j%period==0,j%period==period-1,
       j%period==1,j%period==2]
    for k in (1,2,period):
        v=history[-k] if k<=len(history) else -1
        x.extend(i==v for i in range(10))
    return x

@lru_cache(None)
def weights():
    doc=json.loads(Path(__file__).with_name('pulse56.json').read_bytes())
    return np.array(doc['matrix'],float)*np.array(doc['scale'],float)

def logits(listener,history,depth,prior):
    """Leave return and progress evidence in the original forecast."""
    if not listener.compound or not depth:return prior
    import meter12
    j=len(history)
    x=features(j,listener.period,history)
    anchor=meter12.predict(j,listener.size,listener.cycle,listener.total,history,
                           listener.bank,listener.period,1)
    return np.asarray(x,float)@weights()+(prior-anchor)
