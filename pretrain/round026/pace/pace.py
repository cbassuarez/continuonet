"""Separate the predictive effect of an old gesture from pace and the performer's own habits."""
from collections import defaultdict,Counter
import json,sys
from pathlib import Path
from statistics import median
from math import log2
from hashlib import sha256
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
PRE=HERE.parents[1]/'round025/returns'
sys.path.insert(0,str(PRE))
import fit as old


def data():
    pins=json.loads((PRE/'measurements.json').read_bytes())['hashes']
    def read(name):
        path=ROOT/name
        raw=path.read_bytes()
        assert sha256(raw).hexdigest()==pins[name]
        return raw
    rows=json.loads(read('local/round025/returns/rows.json'))['performed']
    for name in ('fit.py','observations.py','returns25.py','returns25.json'):
        read('pretrain/round025/returns/'+name)
    cells={}
    for cell in map(json.loads,read('local/rhythm/micro-05/performance/cells.jsonl').splitlines()):
        idx=str(cell['work']),cell['player'],cell['take'],cell['position']
        assert idx not in cells
        cells[idx]=cell
    def clock(tag,i):
        prev=[]
        for t in range(i-1,max(i-7,-1),-1):
            c=cells.get((*tag,t))
            if not c or c['seconds']<=0 or c['written']<=0:
                break
            prev.append(c['seconds']/c['written'])
        pulse=median(prev) if prev else .7
        d=cells[(*tag,i)]['written']
        return [log2(pulse),log2(pulse*d)]
    for group in rows.values():
        for r in group:
            tag=r['work'],r['player'],r['take']
            i,j=r['event'],r['source_event']
            a,b=cells[(*tag,i)],cells[(*tag,j)]
            assert i-j==r['lag']>=8 and a['written']==b['written']==r['duration']
            assert old.model.written(b['written'],b['quarter_offset'],b['meter'])==old.model.written(
                    a['written'],a['quarter_offset'],a['meter'])
            r['clock']=clock(tag,i)
            r['before']=clock(tag,j)
            r['manual']=a['source']!='auto' and b['source']!='auto'
    assert sum(map(len,rows.values()))==3887
    return rows


def design(rows):
    recent=old.design(rows)
    clock=old.values(rows,'clock')
    rate=old.values(rows,'rate')
    context=np.column_stack((rate,rate*recent[:,1]))
    center=np.column_stack((recent[:,:4],old.values(rows,'before'),context))
    return dict(pace=np.column_stack((recent,clock)),background=np.column_stack((recent,context)),
                both=np.column_stack((recent,clock,context)),center=center)


def fit(rows):
    n=100*len({r['work'] for r in rows})
    mass=n*old.weights(rows)
    x=design(rows)
    y=old.values(rows,'y')
    cue=old.values(rows,'old')
    model={k:old.logistic(v,y,mass).tolist() for k,v in x.items() if k!='center'}
    model['center']=old.logistic(x['center'],cue,mass).tolist()
    residual=cue-old.sigmoid(x['center']@model['center'])
    model['slope']=float(old.logistic(residual[:,None],y,mass,x['both']@model['both'],False)[0])
    model['original']=old.train(rows)
    return model


def metrics(rows,m):
    if not rows:
        return None
    x=design(rows)
    orig=old.predictions(rows,m['original'])
    p=dict(recent=orig['recent'],r025=orig['full'])
    p.update({k:old.sigmoid(v@m[k]) for k,v in x.items() if k!='center'})
    z=x['both']@m['both']
    mu=old.sigmoid(x['center']@m['center'])
    def use(bit):
        return old.sigmoid(z+m['slope']*(bit-mu))
    p['current']=use(old.values(rows,'old'))
    out={k:old.measure(rows,v) for k,v in p.items()}
    out['support']=dict(old.support(rows),positive=sum(r['y'] for r in rows),manual=sum(r['manual'] for r in rows))
    for ctrl in ('other','wrong'):
        mask=np.array([r[ctrl] is not None for r in rows])
        keep=[r for r in rows if r[ctrl] is not None]
        if keep:
            a=old.measure(keep,p['current'][mask])
            b=old.measure(keep,use(old.values(rows,ctrl))[mask])
            out[ctrl]=dict(n=len(keep),current=a['loss'],control=b['loss'],gain=b['loss']-a['loss'])
    # A proper score is evaluated *before* averaging the reassignments.
    groups=defaultdict(list)
    group=lambda r:(r['work'],r['player'],r['event'],r['source_event'])
    for r in rows:
        groups[group(r)].append(r['old'])
    rates=np.array([np.mean(groups[group(r)]) for r in rows])
    y,w=old.values(rows,'y'),old.weights(rows)
    loss=lambda a: -y*np.log(a)-(1-y)*np.log1p(-a)
    expected=w@(rates*loss(use(1))+(1-rates)*loss(use(0)))
    active=(rates>0)&(rates<1)
    out['reassigned']=dict(loss=expected,gain=expected-out['current']['loss'],groups=len(groups),
                          variable=sum(len(set(g))>1 for g in groups.values()),rows=int(active.sum()))
    return out


def run():
    rows=data()
    train=rows['train']
    model=fit(train)
    source=json.loads((PRE/'returns25.json').read_bytes())
    for k in ('slope','recent','score'):
        assert np.allclose(source[k],model['original'][k],atol=1.e-12,rtol=0)
    musicians=sorted(set(r['player'] for r in train))
    folds={p:fit([r for r in train if r['player']!=p]) for p in musicians}
    out=dict(model=model,panels={},gates={})
    for label,group in rows.items():
        panel=out['panels'][label]=metrics(group,model)
        print(label,{k:round(panel[k]['loss'],5) for k in ('recent','r025','pace','background','both','current','reassigned')})
        if label=='train':
            continue
        panel['manual']=metrics([r for r in group if r['manual']],model)
        panel['players']=[]
        for p in musicians:
            subset=[r for r in group if r['player']==p]
            if subset:
                panel['players'].append(dict(seen=metrics(subset,model),excluded=metrics(subset,folds[p])))
        wins=sum(q['seen']['reassigned']['gain']>0 for q in panel['players'])
        gain=lambda d:d['both']['loss']-d['current']['loss']
        panel['excluded_gain']=np.mean([gain(q['excluded']) for q in panel['players']])
        out['gates'][label]=dict(baseline=bool(gain(panel)>0),prior=bool(panel['reassigned']['gain']>0),
            majority=wins>len(panel['players'])/2,
            **{k:bool(panel[k]['gain']>0) for k in ('wrong','other')})
        print(label,'other',panel['other'],'wrong',panel['wrong'],'reassigned',panel['reassigned'],'players',wins)
    out['pass']=all(all(v.values()) for v in out['gates'].values())
    old.save(HERE/'results.json',out)


if __name__=='__main__':
    run()
