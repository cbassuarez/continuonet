"""Reference the saved runs by exact pitches, times, registration and installed sampler."""
from pathlib import Path
from collections import Counter,defaultdict
import sys,json
import numpy as np
D=Path(__file__).resolve().parent
P=D.parent
L=P.parent/'local'
sys.path.insert(0,str(D))
from forroom160 import pin,digest,assemble,save

def path(v):return L/f'round{v}'
def packet(v,arm):
    x=json.loads((path(v)/('room-'+arm+'.json')).read_bytes())
    assert x['archive']==pin(v)and x['stimuli']==digest(x['rows'])
    return x
def incremental(v,previous):
    rows=packet(v,'first')['rows']
    for u in previous:
        old=packet(u,'first')['rows']
        rows={k:r for k,r in rows.items()if old.get(k)!=r}
    print('additional room tests',len(rows))
    save(v,rows,'remaining')

def validated(v,arm):
    pack=packet(v,arm)
    data=json.loads((path(v)/('render-'+arm+'.json')).read_bytes())
    assert data['archive']==pack['archive']and data['stimuli']==pack['stimuli']
    decay=json.loads((P/'round116/decay.json').read_bytes())
    assert data['engine']==decay['keyboard']and data['instrument']==decay['site']and data['rate']==44100
    assert data['rows'].keys()==pack['rows'].keys()
    for k,w in data['rows'].items():
        assert w['changed']==len(pack['rows'][k]['changes'])
        assert .01<w['peak']<1 and w['rms']>1e-7 and w['before']['active']>0
    return pack['rows'],data['rows']

def summary(rows,lookup):
    n=Counter()
    a=Counter();b=Counter()
    by=defaultdict(Counter);windows=defaultdict(Counter);cases=defaultdict(Counter)
    for k,r in rows.items():
        y=lookup[k];name=k.split('/')[0]
        x,z=y['before'],y['after']
        assert x['lowActive']==z['lowActive']and x['lowActive']>0
        n.update(grips=1,changes=y['changed'])
        def diff(x,z):return {m:z[m]-x[m]for m in x}
        delta=diff(x,z)
        for threshold,(before,after)in zip(['8','16'],y['variants'],strict=True):
            for m,z1 in diff(before,after).items():delta[m+threshold]=z1
        a.update(x);b.update(z)
        by[r['mode']].update(delta)
        by['inversion'if r['bass']%12!=r['roles'][0]else 'root'].update(delta)
        kinds={r['roles'].index(m%12)for m,t,u in r['changes']}
        by[('rootOnly','thirdOnly','fifthOnly')[min(kinds)]if len(kinds)==1 else 'multiple'].update(delta)
        for m,u in delta.items():windows[m]['rose'if u>0 else 'fell'if u<0 else 'same']+=1
        cases[name].update(delta)
    n.update(readings=len(cases))
    delta=Counter()
    for changes in cases.values():delta.update(changes)
    extremes={}
    for m in ('thirdWeak','fifthWeak','both','overRoot','overLow','dominant','triple'):
        z=[c[m]for c in cases.values()]
        extremes[m]=dict(rose=sum(q>0 for q in z),fell=sum(q<0 for q in z),min=min(z),max=max(z))
    def q(k):return [round(float(t),7)for t in np.percentile([lookup[name][k]for name in rows],[0,10,50,90,100])]
    return dict(inputs=digest(rows),outcomes=digest({k:lookup[k]for k in rows}),counts=n,
                before=a,after=b,delta=delta,byGroup=dict(by),grips=dict(windows),readings=extremes,
                rms=q('rms'),relative=q('relative'))

def analyze(v,previous=(),arm='first'):
    rows=packet(v,arm)['rows']
    if arm=='first':assert assemble(v)==rows
    matches={}
    for u in [*previous,v]:
        name=arm if u==v and not previous else 'first'if u=='160'else 'remaining'
        x,y=validated(u,name)
        for k,r in x.items():
            if r==rows.get(k):matches[k]=y[k]
    assert set(matches)==set(rows)
    result=summary(rows,matches)
    out=P/f'round{v}'/('room-'+arm+'.json')
    print(result['counts'],result['rms'])
    print(list(result['delta'].items())[:10])
    print(result['readings'])
    if out.exists():assert json.loads(out.read_bytes())==result
    else:out.write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')

if __name__=='__main__':
    if sys.argv[1]=='increment':incremental(sys.argv[2],sys.argv[3:])
    else:analyze(sys.argv[1],sys.argv[2:])
