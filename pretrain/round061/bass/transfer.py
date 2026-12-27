"""Leave one musician out of the first three works, test that musician on the last two."""
from pathlib import Path
import sys,time,json
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from train import collect,batch,train,forward,features,quantize,metrics,rate,OUT,D

def timing(seed,b,report):
    with np.load(OUT/f'memory-{seed}.npz') as p:
        fp=list(p.values())
    x=features(b,'memory')
    base=forward(fp,b,x)[0]
    out={}
    for label in ('float','f32','f16','q8','q4'):
        if label=='float':q=fp
        elif label.startswith('f'):q=[w.astype('float'+label[1:]).astype('float64')for w in fp]
        else:q=[quantize(w,int(label[1:])) for w in fp]
        y=forward(q,b,x)[0]
        results=rate(y,b,base)
        if label in report:assert results==report[label]
        ns=[]
        for _ in range(50):
            start=time.perf_counter_ns()
            forward(q,b,x)
            ns.append(time.perf_counter_ns()-start)
        out[label]=dict(loaded_weight_bytes=sum(w.nbytes for w in q),
            theoretical_bytes=sum(w.size for w in fp)*{'float':8,'f32':4,'f16':2}.get(label,0) or report['size']['int'+label[1:]],
            median_batch_ms=round(float(np.median(ns))*1e-6,4),test=results,
            long_down=metrics(y,b,b['half']&b['long']&b['valid'],base))
    return out

def main():
    corpus=collect()
    results=json.loads((D/'results.json').read_text())
    report={}
    test=batch([s for s in corpus if s[0]['work']>3])
    for seed in (6101,6102):
        artists=sorted({s[0]['musician'] for s in corpus})
        assert len(artists)==7
        by_player={}
        # Make one prediction matrix per arm, restoring the original column order.
        pooled={arm:np.zeros((*test['y'].shape,5)) for arm in ('score','running','memory')}
        for i,a in enumerate(artists):
            training=batch([s for s in corpus if s[0]['work']<=3 and s[0]['musician']!=a])
            ix=test['artist'][0]==i
            b={k:v[:,ix]for k,v in test.items()}
            assert ix.sum()==10 and int(training['valid'].sum())>0
            scores={}
            for arm in pooled:
                w,_=train(arm,training,seed)
                weights=[quantize(q,8) for q in w]
                p=forward(weights,b,features(b,arm))[0]
                pooled[arm][:,ix]=p
                scores[arm]=rate(p,b)
            by_player[i]=scores
            print(seed,i,flush=True)
        assert all(np.allclose(v.sum(2),1)for v in pooled.values())
        summary={k:rate(v,test) for k,v in pooled.items()}
        wins={arm:sum(m['memory'][str(w)][measure]<m[arm][str(w)][measure]
            for m in by_player.values()for w in (4,5)for measure in ('brier','nll'))for arm in ('running','score')}
        report[seed]=dict(by_player=by_player,summary=summary,wins_of_28=wins,
            timing=timing(seed,test,results['runs'][str(seed)]['memory']))
    (D/'transfer.json').write_text(json.dumps(report,indent=1)+'\n')
if __name__=='__main__':main()
