"""Regression only. R165 actual Play jobs and continued requests, no training or selection."""
from pathlib import Path
import json,sys
from collections import Counter
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from play168 import compact,play,mount,L,SOURCE,trial
from study168 import profile,digest

def verified(fn,cfg):
    import reader,substitution15,keyaudit,figcheck
    r,p=play(fn,cfg)
    if not p:return r,r
    rows=keyaudit.decode(reader.verified24(p))
    assert keyaudit.scan(*rows)['passed'] and substitution15.verify(*rows,p['fingering']['assignments'])
    assert not figcheck.check(p['expanded'],p['sig'],p['events'],.01)['misses']
    summary=compact(r,p)
    proof=r['join29']
    assert proof['before']==(cfg['continuation']['after']or{}).get('digest')
    return r,dict(**summary,**profile(summary['rows'],summary['length'],41),notes=proof['notes'],
                  requested=cfg['seed'],history=proof['after']['digest'],pause=proof['pause_ms'])

def continued(fn,c,seeds):
    out=[]
    prior=None
    for seed in seeds:
        r,v=verified(fn,dict(c,seed=seed,continuation=dict(after=prior,keep=8)))
        out.append(v)
        if 'error'in v:break
        prior=r['join29']['after']
    return out

def check(mode):
    staged=mode=='staged'
    spec,fn=mount(staged=staged)
    traffic=json.loads(SOURCE.read_bytes())
    c=traffic['jobs'][0]
    actual=[]
    for cfg,expected in zip(traffic['jobs'],traffic['replies'],strict=True):
        r,d=verified(fn,cfg)
        assert expected['seed']==r['seed']
        if not staged:
            assert expected['sha256']==r['sha256']
            assert expected['notes']==r['notes']
        actual.append(dict(**d,exact=r==expected,music=expected['notes']==r['notes']))
    results=dict(actual=actual,
                 first=continued(fn,c,[x['seed']for x in traffic['jobs']]+list(range(1370100,1370110))),
                 fixed=continued(fn,c,[531607]*8),
                 studio=continued(fn,c,[531607+7919*j for j in range(8)]))
    examples=[]
    responses=[]
    for seed in (1371015,1371191,531607):
        for figure in ('','53','6'):
            text=c['text'].replace('F2*3','F2'+(':'+figure if figure else '')+'*3')
            r,d=verified(fn,dict(c,text=text,seed=seed))
            assert 'error' not in d
            responses.append(r)
            examples.append(dict(**d,figure=figure))
    results['examples']=examples
    (L/f'responses-{mode}.json').write_text(json.dumps(dict(mode=mode,responses=responses)))
    (L/f'diagnosis-{mode}.json').write_text(json.dumps(results,indent=1))
    for k,seq in results.items():
        print(k,len(seq),[d.get('seed')for d in seq if d.get('half')],sum(d.get('music',False)for d in seq),
              [d.get('error')for d in seq if 'error'in d],flush=True)

def panel():
    spec,fn=mount(staged=True)
    c=json.loads(SOURCE.read_bytes())['jobs'][0]
    data=json.loads((L/'grips.json').read_bytes())
    out=[]
    for j,row in enumerate(data):
        old=row['performance']
        r,d=verified(fn,dict(c,seed=old['seed']))
        original=profile(old['rows'],old['length'],41)
        out.append(dict(seed=old['seed'],before=dict(**old,**original),after=d))
        if(j+1)%48==0:print(len(out),flush=True)
    (L/'screened.json').write_text(json.dumps(out,separators=(',',':')))

if __name__=='__main__':
    if sys.argv[1]=='panel':panel()
    else:check(sys.argv[1])
