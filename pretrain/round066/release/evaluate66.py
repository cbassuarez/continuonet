"""Require gains on both works and unseen performers. Preserve widths and wrong-bit controls."""
from pathlib import Path
import sys,json
import numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from fit66 import dump,data,View,arms,sha,ring66
f=D/'trained.json'
assert sha(f)=='ed0d0deaaa6fa1d686c0afbaa95dde7dba64426acfda2a2780a5359a2dc7664c'
meta=json.loads(f.read_bytes())
for k,h in meta['pins'].items():assert sha(D/k)==h
def predict(d,task,m,packed=False,invert=False,excluded=False):
    p=np.zeros_like(d.f,dtype=float)
    for owner in set(d.musician)if excluded else ('all',):
        sel=d.musician==owner if excluded else d.mask['all']
        model=meta['fits'][task][str(owner)][m]
        x=d.X[m][sel]
        if invert:x[:,1]=1-x[:,1]
        w=model['raw']
        if packed:w=np.array(model['bytes']['q'])*model['bytes']['s']
        p[sel]=1/(1+np.exp(-x@w))
        if packed and not invert:
            for i in np.flatnonzero(sel):
                assert abs(p[i]-ring66.forecast(*d.rows[i][2][:6],spec=model['bytes']))<1.e-12
    return p
def report(d,task):
    selectors={k:d.weight(v)for k,v in d.mask.items() if v.any()}
    players={str(p):d.weight(d.musician==p)for p in set(d.musician)}
    def values(p):
        loss=-np.log(np.where(d.y==1,p,1-p))
        return dict(slices={k:dict(count=int(d.f@d.mask[k]),loss=w@loss,brier=w@((p-d.y)**2),
                observed=w@d.y,predicted=w@p)for k,w in selectors.items()},people={k:w@loss for k,w in players.items()})
    out={}
    for m in arms:
        for b in [False,True]:
            k=m+('-q'if b else '')
            r=values(predict(d,task,m,b))
            held=values(predict(d,task,m,b,excluded=True))
            r.update(excluded=held['slices']['all']['loss'],excludedPeople=held['people'])
            if m=='leaps':r['wrong']=values(predict(d,task,m,b,invert=True))['slices']['all']['loss']
            out[k]=r
    return out
def choose(reports):
    winner='constant'
    decisions={}
    for m in arms[1:]:
        both=[]
        for suff in ('','-q'):
            c=m+suff;ref=winner+suff
            screens={}
            for key in ('4','5'):
                compare=reports['24'][key]
                a,b=compare[c],compare[ref]
                r,s=a['slices']['all'],b['slices']['all']
                win=sum(v<b['people'][k]for k,v in a['people'].items())
                outcome=dict(loss=r['loss']<s['loss'],brier=r['brier']<=s['brier'],
                       excluded=a['excluded']<b['excluded'],majority=win>len(a['people'])/2)
                if m=='leaps':outcome['wrong']=r['loss']<a['wrong']
                for width in ('12','36'):
                    pool=reports[width][key]
                    outcome[width]=pool[c]['slices']['all']['loss']<pool[ref]['slices']['all']['loss']
                screens[key]=dict(check={k:bool(v)for k,v in outcome.items()},wins=int(win),players=len(a['people']))
            passed=all(all(v['check'].values())for v in screens.values())
            decisions[c]=dict(vs=ref,passed=passed,scores=screens)
            both.append(passed)
        if all(both):winner=m
    return dict(winner=winner,decisions=decisions)
def run():
    res={}
    for task in ['grip','middle']:
        reps={}
        for width in [12,24,36]:
            source=data(width)
            reps[str(width)]={k:report(View(source,works,task),task)
                   for k,works in [('fit',[1,2,3]),('4',[4]),('5',[5])]}
        result=choose(reps)
        print(task,result['winner'])
        for m in arms:
            k=m+'-q'
            print(m,*[round(reps['24'][w][k]['slices']['all']['loss'],4)for w in ['fit','4','5']],
                  {w:[k for k,b in s['check'].items()if not b]for w,s in result['decisions'].get(k,{}).get('scores',{}).items()})
        res[task]=dict(choice=result,reports=reps)
    dump(D/'tests.json',dict(method=sha(Path(__file__)),source=sha(f),tasks=res))
    arm=res['grip']['choice']['winner']
    if arm!='constant':
        spec=meta['fits']['grip']['all'][arm]['bytes']
        dump(D/'ring66.json',spec)
        print(ring66.forecast(3,4,91,81,0,1))
if __name__=='__main__':run()
