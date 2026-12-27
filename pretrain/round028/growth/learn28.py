"""Fit regularized score-level roll placement. A work contributes at most 600 grips."""
from collections import Counter,defaultdict
from pathlib import Path
import gzip,json,os,sys,time
for k in ('VECLIB_MAXIMUM_THREADS','OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[k]='1'
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from stream28 import digest,dump,file_of,OUT
import roll28


def ledger():
    raw=(HERE/'ledger.json').read_bytes()
    assert digest(raw)==json.loads((HERE/'inventory.json').read_bytes())['sha256']
    return [r for r in json.loads(raw) if 'reject' not in r]


def read(r):
    raw=gzip.decompress(file_of(r).read_bytes())
    assert digest(raw)==r['features']
    return json.loads(raw)


def collect(files):
    rows=[]
    for f in files:
        _,events=read(f)
        assert len(events)==f['grips'] and sum(v[-2] for v in events)==f['marked']
        for row in events:
            rows.append((f,row))
    return rows


def matrix(rows):
    return np.array([roll28.vector(a[:-2]) for _,a in rows],float)


def indexed(rows,key):
    groups=defaultdict(list)
    for i,(f,r) in enumerate(rows):
        groups[key(f,r)].append(i)
    return groups


def labels(rows):
    return np.array([a[-2] for _,a in rows],float)


def sigmoid(z):
    return 1/(1+np.exp(-np.clip(z,-80,80)))


def fit(rows,x,mode):
    assert {f['split'] for f,_ in rows}=={'train'}
    y=labels(rows)
    stop={'constant':1,'clock':len(roll28.CLOCK),'shape':len(roll28.CLOCK+roll28.SHAPE)}.get(mode,x.shape[1])
    if mode=='shuffle':
        rng=np.random.default_rng(280612)
        for ids in indexed(rows,lambda f,r:f['file']).values():
            y[ids]=rng.permutation(y[ids])
    n=Counter(f['group'] for f,_ in rows)
    w=np.array([min(1.,600/n[f['group']]) for f,_ in rows])
    a=np.zeros(x.shape[1])
    x=x[:,:stop]
    prior=np.full(stop,5.)
    prior[0]=.2
    def cost(b):
        z=x@b
        return w@(np.logaddexp(0,z)-y*z)+.5*prior@(b*b)
    b=np.zeros(stop)
    for _ in range(60):
        p=sigmoid(x@b)
        grad=x.T@(w*(p-y))+prior*b
        if abs(grad).max()<1.e-7:
            break
        h=(x.T*(w*p*(1-p)))@x+np.diag(prior)
        step=np.linalg.solve(h,grad)
        for j in range(20):
            d=step*2**(-j)
            if cost(b-d)<=cost(b)+1.e-9:
                b-=d
                break
    assert abs(grad).max()<1.e-5
    a[:stop]=b
    return a.tolist()


def metrics(rows,models,x=None):
    if x is None:
        x=matrix(rows)
    if len(rows)==0:
        return dict(grips=0)
    y=labels(rows)
    g=indexed(rows,lambda f,r:f['group'])
    matched=defaultdict(list)
    for ids in indexed(rows,lambda f,r:(f['file'],r[0],r[4])).values():
        plain=[i for i in ids if not y[i]]
        if plain:
            for i in ids:
                if y[i]:
                    matched[rows[i][0]['group']].append((i,plain))
    report=dict(grips=len(rows),groups=len(g),marked=int(y.sum()),
        lower_also_marked=sum(int(a[-2] and a[-1]) for _,a in rows),
        marked_groups=len({f['group'] for f,a in rows if a[-2]}),
        matched_groups=len(matched),matched=sum(map(len,matched.values())),scores={})
    losses={}
    for name,w in models.items():
        z=x@w
        p=sigmoid(z)
        loss=np.logaddexp(0,z)-y*z
        group_loss=np.array([loss[ids].mean() for ids in g.values()])
        losses[name]=group_loss
        def average(v):
            return round(float(np.mean(v)),7) if len(v) else None
        def twostep(v):
            return average([v[ids].mean() for ids in g.values()])
        pos=average([loss[ids][y[ids]==1].mean() for ids in g.values() if y[ids].any()])
        acc=[]
        for pairs in matched.values():
            wins=[]
            for i,plain in pairs:
                d=z[i]-z[plain]
                wins.append(np.mean((d>1.e-12)+.5*(np.abs(d)<=1.e-12)))
            acc.append(np.mean(wins))
        report['scores'][name]=dict(loss=average(group_loss),positive=pos,
            brier=twostep((y-p)**2),estimate=twostep(p),matched_accuracy=average(acc))
    report['rate']=twostep(y)
    for name,v in losses.items():
        report['scores'][name]['full_better_groups']=int((losses['full']<v).sum())
    s=report['scores']
    report['passed']=report['matched_groups']>=3 and report['matched']>=10 and all(
        s['full']['loss']<s[k]['loss'] and s['full']['matched_accuracy']>s[k]['matched_accuracy']
        for k in ('clock','shuffle'))
    return report


def main():
    start=time.perf_counter()
    rows=collect(ledger())
    train=[r for r in rows if r[0]['split']=='train' and r[0]['source']!='prior']
    x=matrix(train)
    models={name:fit(train,x,name) for name in ('full','constant','clock','shape','shuffle')}
    for source in ('asap','pdmx'):
        data=[r for r in train if r[0]['source']==source]
        models[source]=fit(data,matrix(data),'full')
    dump(HERE/'weights.json',dict(fields=roll28.KEYS,weights=models))
    assert np.allclose([roll28.score(a[:-2]) for _,a in train[::139]],sigmoid(x[::139]@models['full']),atol=1.e-12)
    panel=defaultdict(list)
    for row in rows:
        f,a=row
        if f['source']=='prior':
            name='R026_'+f['split']
        else:
            name=f['composer'] if f['split']=='test' else 'fit'
        panel[name].append(row)
    result={}
    for name,xs in sorted(panel.items()):
        result[name]=dict(all=metrics(xs,models),grip=metrics([r for r in xs if roll28.eligible(r[1])],models),
                          upper=metrics([r for r in xs if not r[1][-1]],models))
        m=result[name]['all']
        print(name,m['grips'],m['marked'],m['matched'],m['matched_groups'],m['passed'],
              {k:(round(v['loss'],4),v['matched_accuracy']) for k,v in m['scores'].items() if k in ('clock','full','shape')})
    valid=[n for n,r in result.items() if not n.startswith('R026') and n!='fit' and r['all']['passed']]
    transfer=[n for n,r in result.items() if n.startswith('R026') and r['all']['passed']]
    gate=dict(held=valid,prior=transfer,passed=len(valid)>=2 and bool(transfer))
    print(gate)
    dump(HERE/'rolls.json',dict(sets=result,gate=gate,seconds=round(time.perf_counter()-start,2)))


if __name__=='__main__':
    main()
