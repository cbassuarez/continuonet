"""Constructed classification boundaries and evidence checks, no score rescan."""
from pathlib import Path
from collections import Counter
from fractions import Fraction as Q
from dataclasses import replace
from hashlib import sha256
import json,sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
import fit,extract
from pretrain.specials.left.extract import Note
from fit import np

def notes(t,keys,chord=False):
    step=Q(0) if chord else Q(1,4)
    duration=1 if chord else Q(1,4)
    return [Note(t+i*step,t+i*step+duration,k,1,1,1,t+i*step,4) for i,k in enumerate(keys)]

def decisions(seq,banned=()):
    counts=Counter()
    rows=list(extract.observations(extract.windows(seq,banned,counts),counts))
    return counts,rows

def main():
    a=notes(0,[60,63,67,63])
    b=notes(1,[62,65,69,65])
    c=notes(2,[62,65,69],True)
    counts,rows=decisions(a+b+c)
    assert counts['broken_broken']==1 and counts['broken_compact']==1
    assert [r[1:] for r in rows]==[('broken',1),('compact',0)]
    assert rows[0][0][7:9]=='00' and rows[1][0][7:9]=='10'
    _,new=decisions(a+notes(1,[62,65,69],True))
    assert new[0][0]==rows[0][0]  # Next upper texture cannot leak into features.
    assert not decisions(a+b,(1,))[1]
    for kw in [dict(grace=True),dict(reject='tie'),dict(signs=('trill-mark',)),
               dict(segment=4),dict(end=Q(9,8))]:
        assert not decisions(a+[replace(b[0],**kw)]+b[1:])[1]
    assert not decisions(a+b[1:])[1]
    assert not decisions(a+[replace(a[0],end=Q(5,4))]+b)[1]
    assert decisions(a+notes(1,[62,65,65,69]))[1][0][1]=='other'
    assert decisions(a+notes(1,[62,65,74,65]))[1][0][1]=='other'
    assert decisions(a+notes(1,[62,65,69,72]))[1][0][1]=='other'
    data,g,x,y,h=fit.read()
    report=json.loads((D/'results.json').read_text())
    for name,pin in report['pins'].items():assert sha256((D/name).read_bytes()).hexdigest()==pin
    assert not report['compact_evidence']
    assert len(g)==762 and len(set(g))==50 and 'compact' not in y
    assert len(set(k.split('|')[2] for k in data['groups']))==114
    perm=fit.shuffle(g,x,np.random.default_rng(56054))
    assert np.array_equal(perm[:,:7],x[:,:7])
    for key in np.unique(g):
        assert Counter(map(tuple,perm[g==key,7:]))==Counter(map(tuple,x[g==key,7:]))
    for split in ('fit','test','external'):
        mask=np.array([k.startswith(split+'|') for k in g])
        assert report[split]['inventory']==fit.inventory(g[mask],(y[mask]=='broken').astype(float))
        w=fit.weights(g[mask])
        assert np.isclose(w.sum(),1)
        assert np.ptp([w[g[mask]==k].sum() for k in set(g[mask])])<1e-10
    print('PASS isolation, coverage, no future-upper leakage, source assignments and shuffle')

if __name__=='__main__':main()
