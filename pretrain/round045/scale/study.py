"""Pure array study. Read only pinned training and scoring functions from R045."""
from pathlib import Path
from types import SimpleNamespace
import hashlib,os,ast,itertools,json,time
import numpy as np
D=Path(__file__).resolve().parent
P=D.parent
L=D.parents[2]/'local/round045/scale'
designs=[5,11,21]
seeds=[4501,4502,4503]
def widths(n):return [8,32,128]+([320] if n==21 else [])
def sha(b):return hashlib.sha256(b).hexdigest()
def pinned(p,h):
    b=p.read_bytes()
    assert sha(b)==h
    return b
def read(p):return json.loads(p.read_bytes())
def save(p,doc):p.write_text(json.dumps(doc,indent=1)+'\n')
assert __debug__ and all(os.getenv(k)=='1' for k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','VECLIB_MAXIMUM_THREADS'))
fit_src=pinned(P/'learn/fit.py','6e4cc985cc92348dd8a8b938662b56ba3cf27d42b8fa30cdf79c4de399360a73')
f_src=pinned(P/'fingers45.py','47abe08c3c32f3622cb19e30f55304d27adb282e34806633c91ed79650ce33a2')
meta=json.loads(pinned(P/'learn/metrics.json','db044e90668603570ee14fcd564b9b78382cba2c9939987dced4ac150ec7c3cc'))
s=json.loads(pinned(P/'learn/split.json','e16635721c5eec8cf7ec3c1a34f72cef99a205257131fcdde8a9963d11f6da87'))
arrays=dict(np.load(L.parent/'learn/turns.npz'))
assert s['digest']=={k:sha(x.tobytes()) for k,x in arrays.items()}
X,Y,G,S=[arrays[k] for k in ('X','Y','group','split')]
digests=[sha(json.dumps(q['design']).encode()) for q in s['groups']]
assert digests==sorted(set(digests)) and len(digests)==34
for i,q in enumerate(s['groups']):
    assert sum(G==i)==q['n'] and set(S[G==i])=={['fit','dev','held'].index(q['split'])}
assert list(np.unique(G[S==0]))==list(range(21))
assert list(np.unique(G[S==1]))==list(range(21,28))
assert list(np.unique(G[S==2]))==list(range(28,34))

def original(source,names,**deps):
    tree=ast.parse(source)
    tree.body=[r for r in tree.body if isinstance(r,ast.FunctionDef) and r.name in names]
    assert {r.name for r in tree.body}==set(names)
    scope=dict(np=np,**deps)
    exec(compile(tree,'R045_matched','exec'),scope)
    return SimpleNamespace(**{k:scope[k] for k in names})
f=original(f_src,['unpack','logits'])
f.PATHS=tuple((i,j,k) for i,j,k in itertools.product(range(1,6),repeat=3) if i<j and k<j)

def functions(w,seed):
    # Only change the four width and seed literals in the locked train function.
    src=fit_src.decode()
    for old,new in [('default_rng(4501)',f'default_rng({seed})'),('X.shape[1],32',f'X.shape[1],{w}'),
                    ('zeros(32,np',f'zeros({w},np'),('layer(32,len',f'layer({w},len')]:
        assert src.count(old)==1
        src=src.replace(old,new)
    return original(src,['forward','softmax','performance','fit','pack'],f=f)

def fit_all():
    rows=[]
    for d in designs:
        split=np.where((G>=d)&(S==0),3,S)
        n=int((split==0).sum())
        for w in widths(d):
            for seed in seeds:
                r=functions(w,seed)
                start=time.perf_counter()
                p,h=r.fit(X,Y,split)
                seconds=time.perf_counter()-start
                identifier=f'{d}-{w}-{seed}'
                np.savez(L/(identifier+'.npz'),*p)
                a,b=h['curves'][h['epoch']-1]
                if identifier=='21-32-4501':
                    assert h['curves']==meta['context']['curves']
                    packed=json.dumps(r.pack(p,127),separators=(',',':')).encode()+b'\n'
                    assert packed==(P/'hand45.json').read_bytes()
                rows.append(dict(id=identifier,designs=d,width=w,seed=seed,windows=n,exposures=n*40,
                        updates=40*((n+127)//128),params=sum(q.size for q in p),epoch=h['epoch'],
                        train=a,dev=b,gap=b-a,last=h['curves'][-1],seconds=seconds))
                save(L/(identifier+'.json'),h)
    assert len(rows)==30
    winners={}
    for d in designs:
        scores={w:sum(a['dev'] for a in rows if a['designs']==d and a['width']==w)/3 for w in widths(d)}
        winners[str(d)]=min(scores,key=scores.get)
        print(d,scores,winners[str(d)],flush=True)
    frozen=dict(script=sha(Path(__file__).read_bytes()),plan=sha((D/'PLAN.md').read_bytes()),
                digests=s['digest'],widths=winners,rows=rows)
    save(D/'selection.json',frozen)

def test():
    doc=read(D/'selection.json')
    assert doc['script']==sha(Path(__file__).read_bytes())
    assert doc['plan']==sha((D/'PLAN.md').read_bytes())
    r=functions(32,4501)
    rows=[]
    for a in doc['rows']:
        p=list(np.load(L/(a['id']+'.npz')).values())
        train=G<a['designs']
        q=r.forward(X,p)[1]
        packed=f.unpack(r.pack(p,127))
        qb=r.softmax(np.array([f.logits(x,packed) for x in X]))
        seen={x.tobytes() for x in X[train]}
        novel=np.array([x.tobytes() not in seen for x in X])
        held=S==2
        def metrics(y):
            def calc(sel):return r.performance(y[sel],Y[sel])
            return dict(fit=calc(train),dev=calc(S==1),held=calc(held),unseen_features=calc(held&novel),
                    groups={str(k):calc(G==k) for k in range(28,34)})
        raw,byte=metrics(q),metrics(qb)
        assert a['dev']==raw['dev']['loss'] and a['train']==raw['fit']['loss']
        if a['id']=='21-32-4501':
            for k in raw:assert raw[k]==meta['context'][k] and byte[k]==meta['int8'][k]
        rows.append(dict(id=a['id'],raw=raw,byte=byte,
                  changed=int(((q.argmax(1)!=qb.argmax(1))&held).sum())))
    save(D/'scores.json',dict(selection=sha((D/'selection.json').read_bytes()),rows=rows))

if __name__=='__main__':
    fit_all()
    test()
