"""Two conditional opening classes, equalized by piece, musician, take, event."""
from pathlib import Path
from hashlib import sha256
from collections import Counter,defaultdict
from statistics import median
import sys,json
import numpy as np

D=Path(__file__).resolve().parent
ROOT=D.parents[2]
sys.path[:0]=[str(D.parent),str(ROOT/'local/round053/player-6dcb41c88097'),str(D.parents[1]/'round048/roll')]
import touch54 as law
from r025.opening import touch25 as old
import inventory

def write(path,doc):
    path.write_text(json.dumps(doc,indent=1,allow_nan=False)+'\n')

def digest(path):
    return sha256(path.read_bytes()).hexdigest()

def events():
    data=inventory.events()
    path=ROOT/'local/rhythm/micro-05/performance/cells.jsonl'
    assert digest(path)=='f1c8b110225027a091f315f7f8b1d6b69f0de8f2bb3b4a79abab0c502368da03'
    times=defaultdict(dict)
    for r in map(json.loads,path.read_bytes().splitlines()):
        times[r['work'],r['player'],r['take']][r['position']]=r['seconds']/r['written']
    history=defaultdict(dict)
    prior=defaultdict(list)
    people=sorted(set(r['player'] for r in data))
    assert len(people)==7
    for r in data:
        i,tag=r['position'],r['tag']
        if not r['early'] and not r['held'] and r['kind'] in ('compact','up'):
            history[tag][i]=(int(r['kind']=='up'),round(r['width']*1e6))
        x=old.clock(r['duration'],r['pulse'],r['strong'])
        prior[tag].append(old.observation(i,r['kind'],r['width'],x,old.fitted()))
    keep=[]
    for r in data:
        i,tag=r['position'],r['tag']
        if i not in history[tag]:continue
        w,m,k=tag
        j=i
        while i-j<16 and j-1 in times[tag]:j-=1
        past=[history[tag].get(z) for z in range(j,i)]
        periods=[times[tag][z] for z in range(max(j,i-6),i)]
        assert abs(r['pulse']-(median(periods) if periods else .7))<1.e-5
        foreign=(w,people[(people.index(m)+1)%7],k)
        alt=(w,m,1+k%5)
        assert k in range(1,6) and foreign in times and alt in times
        def make(t=tag,lag=None):
            older=[history[t].get(z) if z!=i-(lag or 0) else None for z in range(j,i-4)]
            return law.features(r['duration'],r['pulse'],r['strong'],r['bass'],r['keys'],older+past[-4:])
        x=make()
        base=old.clock(r['duration'],r['pulse'],r['strong'])
        available=[u for u in prior[tag] if i-16<=u[0]<i]
        keep.append(dict(r,x=x,foreign=make(foreign),swap=make(alt),m8=make(lag=8),m16=make(lag=16),
                         y=history[tag][i][0],n=len([1 for a in past[:-4] if a]),
                         first_low=min(r['keys'])==r['keys'][0],p25=old.predict(base,i,available)['up']))
    return keep

def weights(rows):
    counts=Counter(r['tag'] for r in rows)
    takes=Counter(t[:2] for t in counts)
    players=Counter(t[0] for t in takes)
    return np.array([1/(len(players)*players[w]*takes[w,m]*counts[w,m,k])
                     for w,m,k in (r['tag'] for r in rows)])

def sigmoid(z):return 1/(1+np.exp(-z))

def inputs(rows,kind='x'):return np.array([r[kind] for r in rows])

def fit(rows,n=14,shuffle=False):
    assert {r['work'] for r in rows}=={1,2,3}
    w=weights(rows)
    x=inputs(rows)[:,:n]
    y=inputs(rows,'y')
    if shuffle:
        y=np.random.default_rng(540102).permutation(y)
    b=np.zeros(n)
    reg=np.eye(n)*.005
    reg[0,0]=0
    for _ in range(30):
        p=sigmoid(x@b)
        g=x.T@(w*(p-y))+reg@b
        if max(abs(g))<1.e-11:break
        b-=np.linalg.solve((x.T*(w*p*(1-p)))@x+reg,g)
    assert max(abs(g))<1.e-9
    return b

def quant(b):
    scale=float(max(abs(b[1:]))/127)
    q=np.rint(b[1:]/scale).astype(int)
    return dict(version=54,bias=float(b[0]),q=q.tolist(),scale=scale),np.r_[b[0],q*scale]

def metrics(rows,p):
    if not rows:return None
    w=weights(rows)
    assert abs(w.sum()-1)<1e-8
    y=inputs(rows,'y')
    assert len(rows)==len(p) and np.all((0<p)&(p<1))
    return dict(n=len(rows),people=len(set(r['player'] for r in rows)),up=int(y.sum()),
                observed=float(w@y),mean=float(w@p),
                loss=float(-w@(y*np.log(p)+(1-y)*np.log1p(-p))),
                brier=float(w@(y-p)**2),
                calibration=float(sum(abs(w@((np.floor(5*p)==i)*(y-p))) for i in range(5))))

def report(rows,fits):
    people=sorted(fits['exclude'])
    out={}
    inp=inputs(rows)
    p={name:sigmoid(inp[:,:len(b)]@b) for name,b in fits['models'].items()}
    p.update({key:sigmoid(inputs(rows,key)@fits['models']['long']) for key in ('swap','foreign','m8','m16')})
    p['hide']=sigmoid(inp[:,:11]@fits['models']['long'][:11])
    p['old25']=inputs(rows,'p25')
    for name in ('recent','long'):
        p['exclude_'+name]=np.array([sigmoid(np.dot(r['x'][:len(b)],b))
                 for r in rows for b in [fits['exclude'][r['player']][name]]])
    def watch(use):
        ids=[i for i,r in enumerate(rows) if use(r)]
        return {k:metrics([rows[i] for i in ids],v[ids]) for k,v in p.items()}
    out['all']=watch(lambda r:True)
    out['eligible']=watch(lambda r:r['available']>=.45 and r['first_low'] and r['n'])
    out['older']=watch(lambda r:r['n'])
    out['people']={m:watch(lambda r:r['player']==m) for m in people}
    out['sites']=len(set((r['work'],r['position']) for r in rows))
    u=np.random.default_rng(541040+rows[0]['work']).random(len(rows))
    out['byte']=dict(max=float(max(abs(p['byte']-p['long']))),
        draws=int(((p['byte']>=u)!=(p['long']>=u)).sum()),
        map=int(((p['byte']>=.5)!=(p['long']>=.5)).sum()))
    out['gains']={}
    for a,b in (('recent','long'),('recent','byte'),('exclude_recent','exclude_long')):
        out['gains'][b]=sum(bool(s[a]) and s[b]['loss']<s[a]['loss'] for s in out['people'].values())
    for panel in ('all','older','eligible'):
        print(rows[0]['work'],panel,[(k,round(v['loss'],4),round(v['brier'],4),v['n']) for k,v in out[panel].items()
            if v and k in ('recent','long','exclude_recent','exclude_long','swap','old25','hide')])
    print(out['gains'],out['byte'])
    return out

def main():
    rows=events()
    train=[r for r in rows if r['work']<4]
    models={k:fit(train,n) for k,n in dict(clock=4,grip=8,recent=11,long=14).items()}
    models['shuffled']=fit(train,14,True)
    byte,models['byte']=quant(models['long'])
    write(D/'touch54.json',byte)
    law.loaded.cache_clear()
    np.testing.assert_allclose([law.predict(r['x']) for r in rows],sigmoid(inputs(rows)@models['byte']),
                               rtol=0,atol=1.e-14)
    exclude={}
    for m in sorted(set(r['player'] for r in train)):
        subset=[r for r in train if r['player']!=m]
        exclude[m]=dict(recent=fit(subset,11),long=fit(subset,14))
    fits=dict(models=models,exclude=exclude)
    out=dict(pins=inventory.PINS,rows=len(rows),train=len(train),model={k:v.tolist() for k,v in models.items()},
             takes=len(set(r['tag'] for r in train)),sites=len(set((r['work'],r['position']) for r in train)))
    print(len(rows),len(train))
    for w in (0,4,5):
        out[str(w)]=report([r for r in rows if (r['work']<4 if not w else r['work']==w)],fits)
    write(D/'results.json',out)

if __name__=='__main__':main()
