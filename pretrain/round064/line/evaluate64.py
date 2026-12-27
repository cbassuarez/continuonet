"""Held comparisons. Keep both precision views, every loss, and the untouched training state."""
from pathlib import Path
from collections import defaultdict
from hashlib import sha256
import sys,gzip,json
import numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from fit64 import Data,train,law,write,sha,L
def read():
    meta=json.loads((D/'trained.json').read_bytes())
    for file,h in meta['pins'].items():assert sha(D/file)==h
    b=gzip.decompress((L/'train.json.gz').read_bytes())
    assert sha256(b).hexdigest()==meta['weights']=='0d3fe26c6f7d1010f3bbfa9bc718f88b3b3a458f52909d9c48a55978f0709123'
    z=json.loads(b)
    return z['count'],{k:{t:np.array(m)for t,m in w.items()}for k,w in z['nets'].items()},meta

def controls(data,fit):
    rng=np.random.default_rng(64201)
    shuffled=data.x.copy()
    for d in range(3,9):
        loc=[i for i,x in enumerate(data.x)if len(x)==d]
        bank=[i for i,x in enumerate(fit.x)if len(x)==d]
        wt=fit.freq[bank]
        for i,j in zip(loc,rng.choice(bank,size=len(loc),p=wt/wt.sum()),strict=True):
            a,b=fit.x[j],data.x[i]
            h=1 if a[-1]*b[-1]>0 else -1
            shuffled[i]=tuple(h*v for v in a[:-2])+b[-2:]
            assert len(shuffled[i])==len(b)
    return shuffled

def logic(key,xs,table):
    order={'one':1,'two':2,'history':8}[key]
    d=dict(table,max=order)
    return np.array([law.count(d,x)for x in xs])

def apply(data,fit,table,nets,specs):
    x=data.x
    flip=controls(data,fit)
    def rows(p):return np.repeat([p],len(x),axis=0)
    out={'uniform':rows([1/3]*3),'prior':rows(table['prior'])}
    for k in ('one','two','history'):out[k]=logic(k,x,table)
    out['history-null']=logic('history',flip,table)
    vectors={k:train.encode(x,k)for k in (2,8)}
    unrelated=train.encode(flip,8)
    for key,w in nets.items():
        depth=specs[key]['depth']
        q=law.dequant(train.pack(w,depth))
        for name,t in [(key,w),(key+'-q',q)]:
            out[name]=train.forward(t,vectors[depth])[0]
            if depth==8:out[name+'-null']=train.forward(t,unrelated)[0]
            # Compare single-example reader and batch implementations.
            sample=range(0,len(x),max(1,len(x)//31))
            for j in sample:
                np.testing.assert_allclose(law.network(t,x[j][-depth:]),out[name][j],rtol=1.e-12,atol=1.e-14)
    return out
def measure(data,probs):
    vals={}
    flips={}
    for k,p in probs.items():
        assert (p>0).all()and np.max(abs(p.sum(1)-1))<1.e-12
        vals[k]=-np.log(p[np.arange(len(p)),data.y])
        if k.endswith('-q'):flips[k]=int(data.freq[np.argmax(p,axis=1)!=np.argmax(probs[k[:-2]],axis=1)].sum())
    result={}
    for tag,sel in data.tags.items():
        wt=data.weight(tag)
        f=data.freq*sel
        t=np.bincount(data.groups,weights=f)
        rows={}
        for k,v in vals.items():
            avg=np.bincount(data.groups,weights=f*v)/np.maximum(1,t)
            rows[k]=dict(macro=float(wt@v),micro=float(f@v/f.sum()),
                         top=float(wt@(probs[k].argmax(1)==data.y)))
            if tag in ('all','skips','eight','triad'):
                rows[k]['works']={name:float(val) for name,val,n in zip(data.names,avg,t,strict=True)if n}
                assert abs(rows[k]['macro']-np.mean(list(rows[k]['works'].values())))<1.e-10
        result[tag]=rows
    return dict(rows=result,flips=flips)

def compare(rows,model,rivals):
    rival=min(rivals,key=lambda k:rows[k]['macro'])
    micro=min(rivals,key=lambda k:rows[k]['micro'])
    score=rows[model]
    margin=rows[rival]['macro']-score['macro']
    out=dict(rival=rival,gain=margin,microRival=micro,microGain=rows[micro]['micro']-score['micro'])
    if 'works'in score:
        by={k:rows[rival]['works'][k]-v for k,v in score['works'].items()}
        gain=sum(by.values())
        omit=[(gain-x)/(len(by)-1)for x in by.values()]
        out.update(wins=sum(x>0 for x in by.values()),groups=len(by),dropOne=[min(omit),max(omit)])
    return out

def quality(held,key):
    longer=key=='history'or not key.startswith(('two','short'))
    rivals=['uniform','prior','one']
    if key!='two':rivals+=['two']
    if longer:rivals+=['short','short-q','short_adapt','short_adapt-q','short_cold','short_cold-q']
    if '_adapt'in key:
        base=key.split('_')[0]
        suffix='-q' if key.endswith('-q')else ''
        rivals+=[base+suffix,base+'_cold'+suffix]
    final={}
    for name,report in held.items():
        if name=='fit':continue
        rows=report['rows']
        trials={tag:compare(r,key,rivals)for tag,r in rows.items()}
        good=all(trials[t]['gain']>0 for t in ('all','skips'))
        good=good and rows['triad'][key]['macro']<=rows['triad']['uniform']['macro']
        if longer:
            eight=trials['eight']
            trials['control']=compare(rows['eight'],key,[key+'-null'])
            good=good and eight['gain']>0 and 2*eight['wins']>=eight['groups']
            good=good and min(eight['microGain'],trials['all']['microGain'],trials['control']['gain'])>0
        if key.startswith('feedback'):
            comp=key.replace('feedback','long')
            good=good and all(rows[t][key]['macro']<=rows[t][comp]['macro']+.005 for t in ('all','eight'))
        final[name]=dict(passed=bool(good),tests=trials)
    return dict(passed=all(d['passed']for d in final.values()),splits=final)

def decide(reports):
    gates={k:quality(reports,k) for k in ['two','history','short','short-q','short_adapt','short_adapt-q',
                  'long','long-q','long_adapt','long_adapt-q','feedback','feedback-q','feedback_adapt','feedback_adapt-q']}
    def wins(k):return gates[k]['passed']
    def both(k):return wins(k)and wins(k+'-q')
    def better(k,r):
        return all(reports[p]['rows'][t][model]['macro']<reports[p]['rows'][t][r]['macro']
            for p in ['test','external']for t in ['all','eight']for model in [k,k+'-q'])
    choice=None
    if wins('history'):choice='history'
    for k in ['long','feedback']:
        if not both(k):continue
        net=k+'_adapt'if both(k+'_adapt')else k
        if not choice or better(net,choice):choice=net
    if not choice:
        if both('short'):choice='short_adapt' if both('short_adapt')else 'short'
        elif wins('two'):choice='two'
    return gates,choice

def run():
    table,nets,meta=read()
    fit=Data('fit')
    reports={}
    for split in ['fit','test','external']:
        data=fit if split=='fit'else Data(split)
        report=measure(data,apply(data,fit,table,nets,meta['specs']))
        reports[split]=report
    gates,choice=decide(reports)
    out=dict(trained=sha(D/'trained.json'),method=sha(Path(__file__)),reports=reports,gates=gates,choice=choice)
    write(D/'results.json',out)
    for k,spec in gates.items():
        print(k,int(spec['passed']),*[str(part)+' '+str([round(s['tests'][t]['gain'],4)for t in ('all','skips','eight','triad')]) for part,s in spec['splits'].items()])
    print('selected',choice)
    if choice is None:return
    if choice in ('history','two'):
        n=8 if choice=='history'else 2
        asset=dict(table,max=n,table={k:v for k,v in table['table'].items()if len(k)<=n})
    else:
        asset=train.pack(nets[choice],meta['specs'][choice]['depth'])
    write(D/'line64.json',asset)
if __name__=='__main__':run()
