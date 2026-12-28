"""Independently test the geometry, moment, shuffle, split and precision computations."""
from pathlib import Path
import sys,contextlib,io
sys.path.insert(0,str(Path(__file__).resolve().parent))
from check162 import *
from measure162 import summarize
def test():
    # Artificial alternating and continuing motions. Pitch has no role in the clock screen.
    x=np.array([0,4,7,4,-1,-5])
    c=np.array([0,83,169,286,383,480])/1000.
    d=np.array([0,87,167,293,380,476])/1000.
    yes=np.ones_like(x,dtype=bool)
    r=summarize(c,d,x,yes,yes)['pool']
    s=np.stack([np.array(geometry(x.tolist(),i))for i in range(1,len(x)-1)])
    assert s[:,6:9].astype(int).tolist()==[[0,0,0],[1,1,1],[0,0,0],[0,0,0]]
    assert np.allclose(s,np.array([geometry((x+65).tolist(),i)for i in range(1,len(x)-1)]))
    assert geometry([0,9,13],1)is None and geometry([0,4,4],1)is None
    v=np.log(np.diff(np.stack([c,d],1),axis=0))
    y=v[1:]-v[:-1]
    w=np.linspace(-.23,.12,len(names))
    orig=(s@w)[:,None]
    direct=np.mean((orig-y)**2,axis=0)
    perm=np.mean([(orig-y[list(order)])**2 for order in itertools.permutations(range(4))],axis=(0,1))
    assert r['skips']==r['main']==r['certainSkips']
    assert r['return']['n']==1 and r['insideSkips']['n']==2
    assert np.allclose(loss(expand(r['skips']),w),[direct,perm],rtol=0,atol=1e-10)
    assert not summarize(c,d,x,yes,np.zeros_like(yes))['pool'].get('skips')
    assert not summarize(c*5,d*5,x,yes,yes)['pool']
    a,q=byte(w)
    assert max(abs(a-w))<=q['scale']*.5
    assert max(abs(a-np.asarray(q['weights'],dtype=np.int8)*q['scale']))<1e-14

def verify():
    test()
    players={}
    recordings=set()
    for part in ('fit','magna','archive'):
        these=[k for k in keys if book[k]['part']==part]
        persons={book[k]['player']for k in these}
        assert not any(persons&g for g in players.values())
        players[part]=persons
        fresh={book[k]['sha']for k in these}
        assert len(fresh)==len(these)and not recordings&fresh
        recordings.update(fresh)
        if part!='fit':assert (D/(part+'-checks.json')).exists()
    assert len(recordings)==572
    with contextlib.redirect_stdout(io.StringIO()):main()
    print(len(recordings),'files',len(set.union(*players.values())),'credited players')
if __name__=='__main__':verify()
