from common import *
from time import perf_counter
from collections import Counter
counts = Counter()
def watch(base,ctx,noise,head,params,trace):
    assert params is stock
    counts[head]+=1
    return native_choose(base,ctx,noise,head,params,trace)
play.choose=watch
for j in range(2):
    t=perf_counter(); p=reader.chains(**control())
    print(perf_counter()-t, counts)
    print(p.keys(), digest(reader.verified24(p)),str(p['fingering'])[:200],str(p['trajectory'])[:250])
