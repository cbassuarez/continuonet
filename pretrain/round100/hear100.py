"""Teacher-forced transfer to the actual ordinary performance ledger."""
from pathlib import Path
from collections import Counter
import sys,json
import numpy as np
D=Path(__file__).resolve().parent
sys.path[:0]=[str(D.parent/('round'+str(k).zfill(3)))for k in (95,99,98)]
from cross95 import cases,path as archive,read
from assess99 import get,load,digest,examples,law,infer,unpack
from train98 import params
from matrix98 import Examples
from quality98 import report,empirical
from evidence90 import elapsed
from pulse98 import hear,foot,signature,NAMES
R=D.parent/'round098';Q=D.parent/'round099'
def stream(name,c,p,ms=60):
    n,d=map(int,c['meter'].split('/'));length,unit,compound=signature(n,d)
    width=round(unit*960)
    stop=p['segments'][-1]['y']
    assert stop%(length*width)==0
    lows=[h for h in p['hands']if not h['track']]
    rows=p['segments']
    assert len(lows)==len(rows)
    # Use each printed duration through the next figure, ignoring physical early lifts.
    bass=[(s['x'],s['y'],h['pitch'])for s,h in zip(rows,lows,strict=True)]
    right=[(h['tick'],h['end'],h['pitch'])for h in p['hands']if h['hand']=='R']
    assert all(h['track']==2 for h in p['hands']if h['hand']=='R')
    clock=elapsed(p['tempo'])
    data=[];areas=[];j=0
    for t in range(0,stop,width):
        while t>=rows[j]['y']:j+=1
        duration=clock(t,t+width)
        spread=ms*width/duration
        sound=hear(right,t,width,spread)
        low=foot(bass,t,width)
        data.append([low,sound])
        s=rows[j]
        areas.append(dict(meter=c['meter'],division=s['kind']=='diminution'and t+width<=s['y'],
            first=t==s['x'],base=s['action']=='base',candidate=t==s['x']and t+width<=s['y'],
            unchanged=s['x']==t==lows[j]['tick'],step=t//width))
    return (name,name,dict(n=n,d=d,cells=data)),areas

def panel(v='095',ms=60):
    a=read(v)
    batch=[];areas=[]
    for k,c in cases():
        if c['style']!='air':continue
        s,z=stream(k,c,a[k],ms)
        batch.append(s);areas.extend(z)
    return batch,areas
def weights():
    r=load(R/'selection.json')
    res={n:params('9801-'+n,r['fits']['9801-'+n])for n in ('meter','bass','last','history','long')}
    res['byte']=unpack(load(Q/'pulse99.json'))
    return res
def prediction(batch):
    d=Examples(batch)
    empiricalRate=empirical(examples('fit'))
    answers=dict(constant=np.broadcast_to(empiricalRate,d.y.shape))
    models=weights()
    for k,v in models.items():answers[k]=infer(v,d)
    v=models['byte']
    answers['shuffle']=infer(v,Examples(batch,'shuffle'))
    answers['displace']=infer(v,Examples(batch,'displace'))
    answers['reset']=law.probabilities(__import__('learn98').forward(v,d,'zero')[0])
    return d,answers
def evaluate(ms):
    batch,a=panel(ms=ms);d,p=prediction(batch)
    def mask(k):return np.array([z[k]for z in a],bool)
    subsets=dict(all=np.ones(len(a),bool),steady=d.steady,division=mask('division'),base=mask('base'),
                 divisionFirst=mask('division')&mask('first'),change=mask('candidate'))
    for m in sorted(set(d.sig)):subsets[m]=d.sig==m
    out={}
    for label,index in subsets.items():
        r={k:report(d,z,index)for k,z in p.items()}
        top=lambda k:p[k][index,:11].argmax(axis=1)
        out[label]=dict(n=int(index.sum()),sets=len(set(d.ids[index])),
            observed=Counter(NAMES[i]for i in d.y[index,:11].argmax(axis=1)),
            scores={k:v['macro']for k,v in r.items()},disagreements=int((top('byte')!=top('long')).sum()))
    return out
def study():
    return dict(input=digest(archive('095')),choice=digest(R/'selection.json'),pack=digest(Q/'pulse99.json'),
        protocol=digest(D/'PLAN.md'),code=digest(Path(__file__)),grouping={str(i):evaluate(i)for i in (35,60,90)})
if __name__=='__main__':
    doc=study()
    (D/'transfer.json').write_text(json.dumps(doc,indent=1)+'\n')
    for k,v in doc['grouping']['60'].items():
        print(k,v['n'],[round(t['loss'],3)for t in v['scores'].values()],v['disagreements'])
