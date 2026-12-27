"""Group-weighted comparison, using only the training works for fitting."""
from pathlib import Path
import sys,math,json
from collections import Counter
import numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from contacts92 import read,samples,describe,digest
MODELS=('mean','shape','history','support')
def importance(rows):
    c=Counter(r['tag']for r in rows)
    t=Counter(k[:2]for k in c)
    w=Counter(k[0]for k in t)
    out=np.asarray([1/(len(w)*w[k[0]]*t[k[:2]]*c[k])for k in (r['tag']for r in rows)])
    assert np.isclose(out.sum(),1.)
    return out
def xy(rows,name):
    def features(r):
        x=[1.]
        if name!='mean':x.extend([r['direction'],r['whole'],(r['register']-67)/12,r['early']])
        if name in ('history','support'):x.extend([int(r['previous']is not None),
            math.log((r['previous']or 140)/140)])
        if name=='support':x.extend([float(r['kind']==k)for k in ('prior','block','spread')]+
                                 [r['other']/110.,r['anyHigher']])
        return x
    return np.array([features(r)for r in rows],float),np.log(np.asarray([[r['gap'],r['back']]for r in rows],float))
def fit(rows,name):
    x,y=xy(rows,name)
    w=importance(rows)
    penalty=.05*np.eye(x.shape[1]);penalty[0,0]=0.
    beta=np.linalg.solve((x.T*w)@x+penalty,(x.T*w)@y)
    assert np.abs(x.T@(w[:,None]*(x@beta-y))+penalty@beta).max()<1.e-8
    return beta
def predict(rows,name,beta):
    if not rows:return None
    x,y=xy(rows,name)
    err=np.abs(x@beta-y)
    loss=importance(rows)@err
    return dict(loss=round(float(loss.mean()),7),first=round(float(loss[0]),7),second=round(float(loss[1]),7))
def evaluate(train,targets):
    out={}
    selected=[t for t in targets if t['early']]
    for name in MODELS:
        b=fit(train,name)
        out[name]=dict(all=predict(targets,name,b),opening=predict(selected,name,b))
    return dict(total=describe(targets),results=out)
def grouped(rows,idx):
    keys=sorted(set(r['tag'][idx]for r in rows))
    folds=[evaluate([r for r in rows if r['tag'][idx]!=key],[r for r in rows if r['tag'][idx]==key])for key in keys]
    values={k:[rec['results'][k]['all']['loss']for rec in folds]for k in MODELS}
    return dict(folds=folds,mean={k:round(sum(x)/len(x),7)for k,x in values.items()},
        wins={k:sum(u<v for u,v in zip(x,values['mean'],strict=True))for k,x in values.items()})
def freeze(parts):
    rows=samples(parts,{1,2,3})
    work=grouped(rows,0);player=grouped(rows,1)
    # Reject an interleaving coefficient on inadequate opening support even if error drops.
    support=sum(r['kind']=='spread'and r['early'] for r in rows)
    assert support==1
    choices=[k for k in MODELS[1:-1]if work['wins'][k]>=2 and
        all(g['mean'][k]<g['mean']['mean']for g in (work,player))]
    nominee=min(choices,key=lambda k:work['mean'][k]+player['mean'][k])if choices else'mean'
    result=dict(script=digest(Path(__file__)),plan=digest(D/'FIT.md'),inputs=digest(D/'contacts.json'),
        byWork=work,byPlayer=player,nominee=nominee,openingSpreads=support)
    if nominee=='mean':result['selected']='mean'
    else:
        valid=evaluate(rows,samples(parts,{4}));result['validation']=valid
        result['selected']=nominee if valid['results'][nominee]['all']['loss']<valid['results']['mean']['all']['loss']else'mean'
    result['betas']={k:fit(rows,k).tolist()for k in MODELS}
    return result
def final(parts):
    choice=json.loads((D/'choice.json').read_bytes())
    assert json.dumps(choice,sort_keys=True)==json.dumps(freeze(parts),sort_keys=True)
    rows=samples(parts,{1,2,3})
    out=dict(lock=digest(D/'choice.json'),selection=choice['selected'])
    for t in (4,5):out[str(t)]=evaluate(rows,samples(parts,{t}))
    return out

if __name__=='__main__':
    parts=read()
    if sys.argv[1]=='fit':
        x=freeze(parts);name='choice'
        print(x['byWork']['mean'],x['byWork']['wins'],x['byPlayer']['mean'],x['nominee'],x['selected'])
    elif sys.argv[1]=='check':
        x=final(parts);name='checks'
        for k in ('4','5'):print(k,x[k]['total']['n'],{m:r['all']['loss']if r['all']else None for m,r in x[k]['results'].items()})
    else:raise ValueError('use fit or check')
    (D/(name+'.json')).write_text(json.dumps(x,indent=1,allow_nan=False)+'\n')
