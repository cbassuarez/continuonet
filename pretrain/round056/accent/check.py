from pathlib import Path
from collections import Counter,defaultdict
from hashlib import sha256
from statistics import mean
from itertools import product
from math import pi,cos
import json,gzip
D=Path(__file__).resolve().parent
L=D.parents[2]/'local/round056'
read=lambda f:json.loads(f.read_bytes())
def phase(ticks):
    times=[]
    for t in sorted(set(ticks)):
        if not times or t-times[-1]>=90:times.append(t)
    assert all(0<=t<2880 for t in times)
    return len(times),mean(cos(4*pi*t/2880)-cos(6*pi*t/2880) for t in times) if times else 0
def control():
    source=read(D.parent/'pulse/inventory.json')
    data=gzip.decompress((L/'pulse/onsets.json.gz').read_bytes())
    assert sha256(data).hexdigest()==source['rows']
    results=defaultdict(lambda:defaultdict(lambda:defaultdict(list)))
    for k,sections in json.loads(data).items():
        group=source['files'][k]['group']
        if group.startswith('fit|'):continue
        for sig,bars in sections:
            if sig not in ('3/4','6/8'):continue
            for bar in bars:
                n,v=phase(bar)
                if n>=2:results[n][sig][group].append(v)
    rows={}
    for n,pair in sorted(results.items()):
        count={s:sum(map(len,m.values())) for s,m in pair.items()}
        if len(count)!=2 or min(count.values())<5:continue
        scores={s:{g:mean(v) for g,v in m.items()} for s,m in pair.items()}
        rows[n]=dict(bars=count,works=scores,delta=mean(scores['6/8'].values())-mean(scores['3/4'].values()))
    return dict(rows=rows,delta=mean(r['delta'] for r in rows.values()))
def trial(a,b):
    by={}; example=None
    for x,y in zip(a,b,strict=True):
        assert x['instrument']==y['instrument'] and x['seed']==y['seed'] and x['clock']==y['clock']
        assert all(c[1]==750000 for c in x['clock'])
        def bars(r):
            return [[t%2880 for t,u,m,h in r['notes'] if h==2 and t//2880==j] for j in range(8)]
        line=by.setdefault(x['seed'],[])
        for j,(p,q) in enumerate(zip(bars(x),bars(y),strict=True)):
            n,v=phase(p);m,w=phase(q)
            if min(n,m)<2:continue
            diff=len(set(p)^set(q))
            line.append(dict(bar=j,instrument=x['instrument'],left=n,right=m,delta=w-v,changed=diff))
            if not example and x['instrument']=='harpsichord' and n==m and diff>=2:
                example=dict(seed=x['seed'],bar=j,groups=n,changed=diff)
    def summarize(same):
        filtered={k:[r for r in rows if not same or r['left']==r['right']] for k,rows in by.items()}
        values={k:mean(r['delta'] for r in rows) for k,rows in filtered.items() if rows}
        possible=list(product((-1,1),repeat=len(values)))
        p=sum(sum(i*j for i,j in zip(values.values(),combo))>=sum(values.values())-1.e-12 for combo in possible)/len(possible)
        return dict(mean=mean(values.values()),lines=values,p=p,bars=sum(map(len,filtered.values())),
                    changed=sum(r['changed']>0 for rows in filtered.values() for r in rows))
    return dict(all=summarize(False),equal=summarize(True),first=example,rows=by)
if __name__=='__main__':
    out=dict(control=control(),plan=sha256((D/'PLAN.md').read_bytes()).hexdigest())
    print('control',out['control']['delta'])
    if out['control']['delta']>0:
        arms={}
        for name in ('old','grid','candidate'):
            data=read(L/('pairs-'+name+'.json'))
            a,b=arms[name]=[[q for q in data if q['meter']==sig] for sig in ('3/4','6/8')]
            out[name]=trial(a,b)
        out['weights']=trial(arms['grid'][1],arms['candidate'][1])
        for name in (*arms,'weights'):
            v=out[name]
            print(name,{k:(v[k]['mean'],v[k]['bars'],v[k]['changed'],v[k]['p']) for k in ('all','equal')},v['first'])
    (D/'results.json').write_text(json.dumps(out,indent=1)+'\n')
