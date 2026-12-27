"""Three release and attack cells for a quick repetition crossing an actual barline."""
from collections import Counter
from pathlib import Path
import sys,json
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
import measure
import numpy as np

def points(rows):
    counts=Counter(r['tag'] for r in rows)
    performers=Counter(t[:2] for t in counts)
    works=Counter(t[0] for t in performers)
    mass=np.array([1/(len(works)*works[w]*performers[w,m]*counts[w,m,k]) for w,m,k in (r['tag'] for r in rows)])
    assert abs(sum(mass)-1)<1e-9
    pts=np.array([[r['groups']['exposed'][k]/1000 for k in ('offset','gap')] for r in rows])
    return mass,pts

def fit(rows,bins=3):
    assert {r['w'] for r in rows}=={1,2,3}
    mass,pts=points(rows)
    i=np.lexsort((pts[:,1],pts[:,0]))
    edge=np.cumsum(mass[i])
    cells=[]
    for k in range(bins):
        w=np.maximum(0,np.minimum((k+1)/bins,edge)-np.maximum(k/bins,edge-mass[i]))
        assert abs(w.sum()-1/bins)<1e-9
        cells.append((1/bins,*[round(float(v),3) for v in (w@pts[i]/w.sum())]))
    return tuple(cells)

def summary(rows):
    w,pts=points(rows)
    names=['offset','gap','start','header','after_header']
    x=np.array([[r['groups']['exposed'][k]/1000 for k in names] for r in rows])
    return dict(n=len(rows),musicians=len({r['m'] for r in rows}),sites=len({r['site'] for r in rows}),
        takes=len({r['tag'] for r in rows}),means_ms=dict(zip(names,(w@x).round(4).tolist())),
        sd_ms=dict(zip(names,np.sqrt(w@((x-w@x)**2)).round(4).tolist())))

def score(rows,cells):
    w,x=points(rows)
    z=np.array(cells)
    v=z[:,0]
    y=z[:,1:]
    energy=w@np.linalg.norm(x[:,None]-y[None,:],axis=-1)@v-.5*v@np.linalg.norm(y[:,None]-y[None,:],axis=-1)@v
    mae=w@abs(x-v@y)
    return dict(energy=round(float(energy),4),mae_mean=mae.round(4).tolist())

def main():
    rows=[r for r in measure.read()[0] if r['change'] and 'exposed' in r['groups']]
    train=[r for r in rows if r['w']<=3 and r['seam']=='bar']
    other=[r for r in rows if r['w']<=3 and r['seam']=='inside']
    models=dict(bar=fit(train),mean=fit(train,1),inside=fit(other),editorial=((1.,62.,99.),))
    data=dict(train=summary(train),inside=summary(other),models=models,held={})
    for work in (4,5):
        test=[r for r in rows if r['w']==work and r['seam']=='bar']
        data['held'][work]=dict(summary=summary(test),scores={k:score(test,v) for k,v in models.items()})
    code='"""ACoRD 001–003. Quick upper re-strikes crossing the bar. CC BY-NC-SA 4.0.\n\nEach cell is (mass, new attack minus new bass in ms, new attack minus prior release in ms).\nTiming only. The caller must check occupancy, register and obligations.\n"""\nCELLS = (\n'
    for mass,a,b in models['bar']:code+=f'    (1/3, {a}, {b}),\n'
    (D/'seam54.py').write_text(code+')\n')
    (D/'timing.json').write_text(json.dumps(data,indent=1,allow_nan=False)+'\n')
    print(data)
if __name__=='__main__':main()
