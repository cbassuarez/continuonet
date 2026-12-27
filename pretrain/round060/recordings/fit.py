"""Read sufficient statistics from screen.py. No performance timelines."""
import sys,json,hashlib
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from screen import HERE,OUT,TRAIN,VALID,CONTRAST,supplementary

groups=dict(train=TRAIN,same=VALID[:1],others=VALID[1:],contrast=CONTRAST,external=supplementary())
library={k:json.loads((OUT/(k+'.json')).read_bytes())for keys in groups.values() for k in keys}
def subset(keys,strict):
    return {k:[s for s in library[k]['accepted'] if not strict or s['strict']] for k in keys}

def mean(keys,strict=False,clock='bright'):
    data=[np.mean([s[clock] for s in seq],axis=0) for seq in subset(keys,strict).values() if seq]
    return np.mean(data,axis=0) if data else None

def weighted(x,w):
    i=np.argsort(x)
    y=np.array(w)[i]
    return np.interp([.25,.50,.75],(np.cumsum(y)-y/2)/sum(y),np.array(x)[i])

def describe(keys,strict=False):
    a=[seq for seq in subset(keys,strict).values() if seq]
    rows=[r for seq in a for r in seq]
    w=[1./len(seq) for seq in a for _ in seq]
    counts={k:sum(r[k] for r in rows) for k in ('strikes','matched','same','ambiguous','extra','kept','historyPairs','turnGaps')}
    med=[r['quartilesMs'][1] for r in rows]
    spread=[(z-x) for r in rows for x,y,z in [r['quartilesMs']]]
    return dict(recordings=len(keys),represented=len(a),passages=len(rows),
        candidates=sum(library[k]['candidates'] for k in keys),pairedMovements=sum(r['sweeps']>1 for r in rows),
        clocks=np.sum([library[k]['clocks'] for k in keys],axis=0).tolist(),
        **counts,medianMs=weighted(med,w).round(4).tolist() if rows else [],
        iqrMs=weighted(spread,w).round(4).tolist() if rows else [],
        harmonicErrorMs=float(np.median([r['harmonicDisagreementMs'] for r in rows])) if rows else None)

def train():
    a=mean(TRAIN)
    # Columns 1 and 2 encode the available previous three gaps and
    # whether any history exists. Center on train only.
    t=np.eye(7)[:,:6]
    t[2,1]=-a[0,6]
    t=t[:,[0,1,3,4,5]]
    fits={}
    for name,n in [('pooled',1),('pace',2),('reachTurn',4),('direction',5)]:
        x=t[:,:n]
        reg=np.eye(n)*.02
        reg[0,0]=0
        beta=np.linalg.solve(x.T@a@x+reg,x.T@a[:,6])
        scale=float(abs(beta).max())/127
        q=np.rint(beta/scale).astype(int)
        def loss(keys,strict,clock,coef):
            m=mean(keys,strict,clock)
            if m is None:return None
            diff=x@coef
            diff[-1]=-1
            return round(float(diff@m@diff),8)
        fits[name]=dict(float=beta.tolist(),byte=q.tolist(),scale=scale,
            tests={title:{group:loss(keys,strict,clock,coef) for group,keys in groups.items()} for title,strict,clock,coef in [
               ('full',False,'bright',beta),('int8',False,'bright',q*scale),('strict',True,'bright',beta),
               ('otherClock',False,'harmonic',beta)]},
            perTrack={k:loss([k],False,'bright',beta)for k in library if library[k]['accepted']})
    return fits

if __name__=='__main__':
    fits=train()
    summary={name:describe(keys)for name,keys in groups.items()}
    strict={name:describe(keys,True)for name,keys in groups.items()}
    # The locked Stella sets have no qualifying material. No learned
    # history or movement effect is authorized from this screen.
    assert not summary['same']['passages'] and not summary['others']['passages']
    pace=summary['train']
    model=dict(centerMs=pace['medianMs'][0],iqrMs=pace['iqrMs'][1],
               pooledByte=fits['pooled']['byte'],pooledScale=fits['pooled']['scale'])
    out=dict(groups=groups,summary=summary,strict=strict,models=fits,selected='pooled',brisk=model,
             sources={k:{**r['meta'], 'clocks':r['clocks'],'candidates':r['candidates'],
               'accepted':[{a:b for a,b in s.items() if a not in ('harmonic','bright')}for s in r['accepted']]}for k,r in library.items()})
    (HERE/'fit.json').write_text(json.dumps(out,indent=1,ensure_ascii=False)+'\n')
    (HERE/'speed60.json').write_text(json.dumps(model,indent=1)+'\n')
    for g,s in summary.items():print(g,s)
    for name,f in fits.items():print(name,f['tests']['full'],f['tests']['strict'])
    print('strict',strict['train'])
    print('model',model)
