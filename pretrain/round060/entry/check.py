"""Check sealed study inputs, reference controls and portable contact predictions."""
import sys,json
from pathlib import Path
from itertools import permutations
sys.path.insert(0,str(Path(__file__).resolve().parent))
from fit import D,entry60,digest,examples,learn,targets,evaluate,np,probability,train
from samples import read

def local_tests():
    # The threshold is determined by time, pitch order and actual overlap.
    obs=lambda c:entry60.observe(44,.6,c)
    a=[(55,.0,.3),(62,.024,.3)]
    assert obs(a)[:3]==(2,1,1)
    assert obs([(62,.0,.3),(55,.024,.3)])[:3]==(2,1,0)
    assert obs([(55,.001,.3),(62,.024,.3)])[:3]==(2,0,0)
    assert obs([(55,.0,.05),(62,.024,.3)])[0]==0
    assert obs(a+[(67,.048,.4)])[:3]==(3,1,1)
    assert obs(a+[(67,.047,.4)])[:3]==(3,0,0)
    assert obs(a+[(55,.048,.4)])[0]==0
    assert obs(a+[(70,.048,.4)])[0]==0
    assert obs(a+[(70,-.2,.005)])[-1]==1
    assert obs(a+[(70,-.2,0)])[-1]==0
    assert obs(a)==obs(a+[(70,.61,.89)])
    assert obs(a)==obs([(55,.0,2.7),(62,.024,.7)])
    for shape in ((55,62),(55,55,62),(55,62,68),(47,51,54)):
        try:entry60.predict(shape,44,1,.7,True,True,False,0,43,[])
        except ValueError:pass
        else:raise AssertionError('Expected refusal')

def main():
    local_tests()
    locked=json.loads((D/'results.json').read_text())
    assert locked['candidate'] and all(digest(D/k)==h for k,h in locked['code'].items())
    rows,histories=examples()
    train_rows=[r for r in rows if r['tag'][0]<=3 and r['binary']]
    ref=train(train_rows,'both')
    weights=entry60.fitted()
    assert ref=={k:weights[k]for k in ref}
    count=0
    # Independently reconstruct all prior observations after deleting every future
    # attack and clipping every held key at the decision boundary.
    for tag,seq,cells,notes in read():
        h=[]
        for j,c in sorted(cells.items()):
            if j-1 not in cells:h=[]
            assert histories[tag][j]==tuple(h)
            t,z=(round(1e6*c[k]) for k in ('on','end'))
            notes_prior=[(m,(a-t)/1e6,(min(u,z)-t)/1e6)for m,a,u in notes if a<z and u>t]
            h.append(entry60.observe(c['bass'],(z-t)/1e6,notes_prior))
            count+=1
    assert count==16122
    all_pred=0
    for r in rows:
        expected=probability(r,ref)
        keys,*other=r['args']
        for k in permutations(keys):
            assert entry60.predict(k,*other,r['history'])==expected
            all_pred+=1
        assert entry60.predict(*r['args'],list(reversed(r['history'])))==expected
    held={}
    for w,n,lag16 in [(4,318,.4976446),(5,377,.4633471)]:
        study=locked['held'][str(w)]['primary']
        hold=[r for r in rows if r['tag'][0]==w and r['binary']]
        assert len(hold)==n and study['all']['scores']['R025lag16']['loss']==lag16
        y=np.array([entry60.predict(*r['args'],r['history'])for r in hold])
        assert evaluate(hold,y)==study['all']['scores']['both']
        assert all(s['scores']['both']['loss']<s['scores']['score']['loss']for s in (study['all'],study['long']))
        held[w]={}
        for size in (2,3):
            eligible=[];delta=[]
            for r,p in zip(hold,y):
                h=list(r['history'])
                ix=[i for i,c in enumerate(h) if c[0]==size]
                if not ix:continue
                # Mask only the latest group, retaining the true hold flag and clock.
                j=ix[-1]
                h[j]=(0,0,0,0.,h[j][4])
                new=entry60.predict(*r['args'],h)
                eligible.append(r)
                delta.append(abs(new-p))
            held[w][size]=dict(eligible=len(eligible),mean_shared_threshold_mass=round(float(learn.weights(eligible)@delta),7))
    stats=dict(observations=count,permutations=all_pred,exposed=held,model=digest(D/'entry60.json'))
    (D/'checks.json').write_text(json.dumps(stats,indent=1)+'\n')
    print(stats)
if __name__=='__main__':main()
