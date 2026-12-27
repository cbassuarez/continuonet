"""Diagnostic on the R049 support with frozen training distributions."""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from analysis import weights,D,digest,read,runs,groups,np,short
ROOT=D.parents[2]
old=ROOT/'pretrain/round048/roll/inventory.py'
atoms=ROOT/'local/round058/player-19c3d6059941/r049/gaps49.json'
assert digest(old)=='fcbd1a9ce8956cb1750a73c76295a1b0ac6e0e58841f7150e905ca25e729077e'
assert digest(atoms)=='d5ca9a913baf2a95022f87e84ccfc7d595bdaa99c8e47c5905d913db40fe8b3a'
sys.path.insert(0,str(old.parent))
import inventory

def metrics(rows,pts,w,scale):
    assert abs(sum(w)-1)<1e-10 and min(scale)>0
    x=np.array([[r['width']*r['ratio']*1000,r['width']*(1-r['ratio'])*1000] for r in rows])
    dist=lambda u,v:np.linalg.norm(u[:,None]-v[None,:],axis=2)
    diam=w@dist(pts,pts)@w
    energy=(dist(x/scale[:,None],pts)@w-.5*diam)*scale
    offered=pts.sum(axis=1)*scale[:,None]
    offset=np.array([r['first']*1000 for r in rows])
    late=((offered+offset[:,None])>240)@w
    return dict(energy_ms=short(weights(rows)@energy),late_mass=short(weights(rows)@late))

def compare():
    v=json.loads((D/'results.json').read_text())['primary']['rise']
    speed=v['speed']
    center=speed['geometric_quarter']
    masses,width,frac=np.array(json.loads(atoms.read_text())['atoms']).T
    width=1000*width
    pts=np.column_stack((width*frac,width*(1-frac)))
    wu=np.repeat(width,4)
    chunks=np.tile(v['shape']['quarter_mass_centres'],len(width))
    grid=np.column_stack((wu*chunks,wu*(1-chunks)))
    parts=read()
    samples=[r for r in groups(runs(parts)[0])['rise']if r['tag'][0]<=3]
    empirical=np.array([r['gaps'] for r in samples])
    beat={(tag,j):1000*cells[j-1]['seconds']/cells[j-1]['written']for tag,seq,cells,notes in parts for j in cells if j-1 in cells}
    cases=[r for r in inventory.events() if r['kind']=='up' and not r['early'] and not r['held']]
    assert sum(r['work']<=3 for r in cases)==283
    report={}
    for w,n in ((4,92),(5,112)):
        base=[r for r in cases if r['work']==w]
        assert len(base)==n
        for k in ('observed','previous','previous_median'):
            rows=[r for r in base if k!='previous' or (r['tag'],r['position']) in beat]
            quarter=np.array([beat[r['tag'],r['position']] if k=='previous' else
                       1000*r['pulse'] if k=='previous_median' else 1000*r['available']/r['duration'] for r in rows])
            ones=np.ones(len(rows))
            out=report[str(w)+'_'+k]=dict(n=len(rows),r049=metrics(rows,pts,masses,ones))
            for kind in ('slope','within','scaled'):
                factor=(quarter/center)**speed['slopes'][kind]
                out[kind]=metrics(rows,pts,masses,factor)
            out['split']=metrics(rows,grid,np.repeat(masses/4,4),ones)
            out['empirical']=metrics(rows,empirical,weights(samples),ones)
    return report

if __name__=='__main__':
    out=compare()
    (D/'strict.json').write_text(json.dumps(out,indent=1,allow_nan=False)+'\n')
    for k,r in out.items():print(k,r['n'],[(m,a['energy_ms'],a['late_mass'])for m,a in r.items()if m!='n'])
