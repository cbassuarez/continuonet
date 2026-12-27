"""Estimate the opening probabilities from closed earlier grips. No player ids in the model."""
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import sys,json
import numpy as np
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
SOURCE=ROOT/'local/round022/gesture'
sys.path.insert(0,str(HERE))
import touch25 as law

ROWS='7c29769b84f1e339f532b9e5693b01ac4b99af494093e9f5e1a2fdb274847f70'
INC='84bff5231d167cb9b8b7c1f9217a705154b0330a5ac7ad9dbe1c8fe7f037fe74'
CLASSES=law.KINDS
MODES=('clock','last','recent','long')


def read():
    raw=(SOURCE/'rows.jsonl').read_bytes()
    old=(SOURCE/'models.json').read_bytes()
    assert sha256(raw).hexdigest()==ROWS and sha256(old).hexdigest()==INC
    data=[json.loads(s) for s in raw.splitlines()]
    assert len(data)==5706
    for r in data:
        r['x']=law.clock(r['duration'],r['pulse'],r['strong'])
        r['tag']=r['work'],r['player'],r['take']
        r['y']=CLASSES.index(r['kind'])
    return data,json.loads(old)


def prior(rows,model):
    table=defaultdict(list)
    for r in rows:
        mem=table[r['tag']]
        i=r['position']
        assert not mem or mem[-1][0]<i
        mem.append(law.observation(i,r['kind'],r['width'],r['x'],model))
    return table


def inputs(rows,model):
    table=prior(rows,model)
    return [np.array([law.features(r['x'],r['position'],[u for u in table[r['tag']] if u[0]<r['position']],v)
                     for r in rows]) for v in MODES[1:]]


def weights(rows):
    counts=Counter(r['tag'] for r in rows)
    players=Counter(t[:2] for t in counts)
    works=Counter(t[0] for t in players)
    return np.array([1./(len(works)*works[w]*players[w,m]*counts[w,m,k])
                     for w,m,k in (r['tag'] for r in rows)])


def solve(x,y,w):
    # Multinomial ridge with a free common intercept fixed by the minimum norm.
    n,d=x.shape
    assert (n,4)==y.shape and abs(w.sum()-1)<1.e-8
    coef=np.zeros((d,4))
    reg=np.full((d,1),.005)
    reg[0]=0
    def calc(beta):
        scores=x@beta
        scores-=scores.max(1,keepdims=True)
        exp=np.exp(scores)
        logp=scores-np.log(exp.sum(1,keepdims=True))
        return -.0-float(w@(logp*y).sum(1))+.5*float((reg*beta**2).sum()),np.exp(logp)
    for step in range(30):
        cost,p=calc(coef)
        g=x.T@((p-y)*w[:,None])+reg*coef
        if np.max(abs(g))<1.e-10:
            break
        h=np.zeros((4,d,4,d))
        for j in range(4):
            for k in range(4):
                q=w*p[:,j]*((j==k)-p[:,k])
                h[j,:,k,:]=(x.T*q)@x
            h[j,:,j,:]+=np.diagflat(reg)
        h=h.reshape(4*d,4*d)
        change=np.linalg.solve(h+1.e-10*np.eye(4*d),g.T.flatten()).reshape(4,d).T
        rate=1.
        while rate>1.e-7 and calc(coef-rate*change)[0]>cost+1.e-13:
            rate*=.5
        coef-=rate*change
    assert np.max(abs(g))<1.e-8
    return coef.T.tolist()


def fit(rows):
    assert {r['work'] for r in rows}=={1,2,3}
    y=np.eye(4)[[r['y'] for r in rows]]
    w=weights(rows)
    model=dict(format=1,classes=list(CLASSES),clock=solve(np.array([r['x'] for r in rows]),y,w))
    design=inputs(rows,model)
    for variant,x in zip(MODES[1:],design,strict=True):
        model[variant]=solve(x,y,w)
    # Rotate targets independently in each take. The observed prefix stays true.
    rng=np.random.default_rng(250517)
    targets=y.copy()
    by_take=defaultdict(list)
    for i,r in enumerate(rows):
        by_take[r['tag']].append(i)
    for ids in by_take.values():
        targets[ids]=y[rng.permutation(ids)]
    model['shuffled']=solve(design[-1],targets,w)
    model['width']=float(np.median([r['width'] for r in rows if r['kind']=='up']))
    return model


def classify(rows,model,old):
    table=prior(rows,model)
    people=sorted(set(r['player'] for r in rows))
    values=[]
    for r in rows:
        w,m,n=r['tag']
        i=r['position']
        x=r['x']
        past=[u for u in table[r['tag']] if u[0]<i]
        alt=[u for u in table[(w,people[(people.index(m)+1)%len(people)],n)] if u[0]<i]
        p={v:law.predict(x,i,past,v,model)['classes'] for v in MODES}
        p['foreign']=law.predict(x,i,alt,'long',model)['classes']
        p['shuffled']=law.distribution(model['shuffled'],law.features(x,i,past,'long'))
        p['older_hidden']=law.predict(x,i,[u for u in past if u[0]>=i-4],'long',model)['classes']
        p['one_hidden']=law.predict(x,i,[u for u in past if u[0]!=i-8],'long',model)['classes']
        p['wide_hidden']=law.predict(x,i,[u for u in past if u[0]!=i-16],'long',model)['classes']
        p['fixed']=law.distribution(old['fixed']['choice'],[1.])
        a,b,c=sorted(r['keys'])
        prev=r['previous']
        base=x+[(a-60)/12,(a-r['bass']-15)/12,(b-a-4)/4,(c-b-4)/4]
        base+=[float(bool(prev) and prev[0]==k) for k in CLASSES]+[min(prev[1]/.1,2.5) if prev else 0.]
        p['R022']=law.distribution(old['history']['choice'],base)
        values.append((r,p,len(past),[i-u[0] for u in past]))
    return values


def evaluate(items):
    if not items:
        return None
    rows=[r for r,*_ in items]
    y=np.array([r['y'] for r in rows])
    w=weights(rows)
    take=y<2
    wb=weights([r for r in rows if r['y']<2])
    results={}
    for name in items[0][1]:
        p=np.array([prediction[name] for r,prediction,*_ in items])
        hit=p[np.arange(len(rows)),y]
        rise=p[take,1]/p[take,:2].sum(1)
        truth=y[take]
        binary=-(truth*np.log(rise)+(1-truth)*np.log(1-rise))
        ece=sum(abs((wb*((rise*10).astype(int)==i))@(rise-truth)) for i in range(10))
        results[name]=dict(loss=round(float(-w@np.log(hit)),7),up=round(float(wb@binary),7),
                   brier=round(float(wb@((rise-truth)**2)),7),ece=round(float(ece),7))
    return dict(n=len(rows),binary=int(take.sum()),losses=results)


def report(items):
    split={}
    for w in [4,5]:
        subset=[i for i in items if i[0]['work']==w]
        people=sorted(set(i[0]['player'] for i in subset))
        summary=evaluate(subset)
        summary['players']=[evaluate([i for i in subset if i[0]['player']==m]) for m in people]
        for tag,choose in [('aligned',lambda i:i[0]['alignment']=='full'),
                           ('first',lambda i:i[2]==0),('eight',lambda i:8 in i[3]),('sixteen',lambda i:16 in i[3])]:
            summary[tag]=evaluate([i for i in subset if choose(i)])
        split[str(w)]=summary
    split['all']=evaluate(items)
    return split


def write(name,doc):
    (HERE/name).write_text(json.dumps(doc,sort_keys=True,indent=1,allow_nan=False)+'\n')


def main():
    data,old=read()
    train=[r for r in data if r['work']<=3]
    test=[r for r in data if r['work']>=4]
    model=fit(train)
    write('touch25.json',{k:v for k,v in model.items() if k!='shuffled'})
    saved=law.fitted()
    assert all(v==model[k] for k,v in saved.items())
    full=classify(test,dict(saved,shuffled=model['shuffled']),old)
    all_people=sorted({r['player'] for r in train})
    held=[]
    for person in all_people:
        fold=fit([r for r in train if r['player']!=person])
        held.extend(i for i in classify(test,fold,old) if i[0]['player']==person)
    assert len(held)==len(full)
    panels=dict(shared=report(full),unseen=report(held))
    gates={}
    for criterion in ['loss','up']:
        gates[criterion]={}
        for v in ['clock','last','recent','foreign']:
            gains=[]
            for key,work in [('shared','4'),('shared','5'),('unseen','all')]:
                p=panels[key][work]['losses']
                gains.append(round(p[v][criterion]-p['long'][criterion],7))
            gates[criterion][v]=gains
    write('metrics.json',dict(rows=ROWS,rival=INC,panels=panels,gains=gates,observed=len(data)))
    print(gates)
    for w in ['4','5']:
        print(w,panels['shared'][w]['losses'])


if __name__=='__main__':
    main()
