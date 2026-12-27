"""Verify eligibility, whole-work isolation, matched support and archived outputs."""
from pathlib import Path
from fractions import Fraction as Q
import json
import sys

D = Path(__file__).resolve().parent
sys.path.insert(0,str(D))
import evaluate as ev
from observe import ROOT, LOCAL, digest, observe


def boundaries():
    # A simultaneous chord followed by a tie on beat 2. Only the later
    # reattack counts. A release before beat 2 creates silence there.
    tied = [(0,1,60,True),(0,1,64,True),(1,2,60,False),(2,3,60,True)]
    rest = [(0,1,60,True),(2,3,60,True)]
    first = [('3/4',v,None,False) for v in [tied,rest]]
    data = observe(first+[('3/4',tied,None,True),('3/4',tied,'tie',False)],'3/4')
    assert data['filters']=={'counted':2,'tie':1,'boundary':1}
    a,b = data['cells']
    assert a['count']==2 and a['on']==0 and a['held_only']==a['silent']==1
    assert b['on']==2 and a['u_bars']==1 and b['u_bars']==1
    q = Q(3,2)
    sample = [(0,q,60,True),(q,q+1,62,True),(q+1,3,60,True)]
    row, = observe([('6/8',sample,None,False)],'6/8')['cells']
    assert row['on']==row['inside']==1 and row['count']==3


def audit():
    saved = json.loads((D/'results.json').read_bytes())
    per_work = json.loads((LOCAL/'details.json').read_bytes())
    for p,d in ev.CREDITS['inputs'].items():
        assert digest(ROOT/p)==d
    for p,d in saved['pins'].items():
        assert digest(D/p)==d
    for name,section in per_work.items():
        if 'main' not in section:
            continue
        for key,data in section.items():
            if key=='permuted':
                assert len(data['gains'])==data['assignments']==21
                continue
            assert saved[name][key]['arms']==data['arms']
            bank = ev.cells('inside' if key=='interior' else 'on',key=='unique')
            for k,item in data['works'].items():
                train = item['train']
                a = ev.INFO[k]
                for j in train:
                    b = ev.INFO[j]
                    assert b['edition']!=a['edition'] and b['meter']==a['meter']
                    if name!='keyboard 6/8':
                        assert b['composer']!=a['composer']
                    if not name.startswith('keyboard') or key=='uploader':
                        assert b['uploader']!=a['uploader']
                    if key=='role':
                        assert b['role']==a['role']
                n = y = 0
                for context,(count,hits) in bank[k].items():
                    labels = {ev.LABEL[j] for j in train if context in bank[j]}
                    if len(labels)==2:
                        n+=count
                        y+=hits
                    assert (len(labels)==2)==(context[0] in item['supported'])
                assert n==item['n'] and y==item['hits']
                if n:
                    assert abs(item['coin']-0.69314718)<1e-6
                    assert item['coin_brier']==.25
    for meter in ('3/4','6/8'):
        assert not saved['decision '+meter]['recommend']
        assert saved['decision '+meter]==ev.summary(saved['keyboard '+meter],saved['transfer '+meter])
    print('Boundary checks, all work folds, exact support, input hashes and decisions passed.')


if __name__=='__main__':
    boundaries()
    audit()
