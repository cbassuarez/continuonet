"""Audit the numeric correction actually embedded in the reader, with gaps at split figures."""
from pathlib import Path
from statistics import median
from time import perf_counter_ns
import sys,os,tracemalloc,json
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import quant27 as fit
from quant27 import g,run


def main(player):
    sys.path.insert(0,str(player))
    from r027 import memory27
    data=json.loads((HERE/'results.json').read_bytes())
    ref=fit.models(data)['post8']
    _,panels=run.matrices()
    out=dict(player=player.name,rows={},bytes=(player/'r027/state.bin').stat().st_size)
    memory27.weights.cache_clear()
    tracemalloc.start()
    state=memory27.History()
    out['retained_python_bytes'],out['load_peak_python_bytes']=tracemalloc.get_traced_memory()
    tracemalloc.stop()
    for k,w in ref.items():
        np.testing.assert_array_equal(w,state.weights[k])
    for split,group in panels.items():
        xs,mask=group['x'],group['valid']
        ref_logits=g.step(ref,group,learn=False)[1]
        t,n,_=xs.shape
        observed=np.zeros((t,n))
        for i in range(n):
            state.reset()
            for j in range(t):
                observed[j,i]=state.prior()+group['b'][j,i]
                state.advance(xs[j,i].tolist() if mask[j,i,0] else None)
        diff=abs(observed-ref_logits).max()
        assert diff<1e-10
        p=g.logistic(observed[group['idx']])
        held=fit.old.measure(group['rows'],p)
        assert abs(data['scores'][split]['post8']['all']['loss']-held['loss'])<1.e-11
        out['rows'][split]=dict(scores=len(p),max_logit_error=float(diff),**held)
    seq=[x.tolist() for x,flag in zip(xs[:,0],mask[:,0]) if flag[0]]
    times=[]
    for i in range(31):
        state.reset()
        start=perf_counter_ns()
        for row in seq:
            state.prior()
            state.advance(row)
        times.append((perf_counter_ns()-start)/(1e3*len(seq)))
    out['us_per_prior_and_update']=median(times)
    fit.old.save(HERE/'readback.json',out)
    print(out)


if __name__=='__main__':
    main(Path(sys.argv[1]).resolve())
