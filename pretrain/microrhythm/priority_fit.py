"""One MR05 pairwise fit with fixed offsets and matched-duration comparisons."""
from collections import defaultdict,Counter
from hashlib import sha256
import json
from pathlib import Path
import numpy as np
import priority,grace_prior

OUT=Path(__file__).resolve().parents[2]/'local/rhythm/micro-05'
SOURCE=OUT/'score/rows.jsonl'
OLD=OUT.parent/'micro-04/prior'
STAGES=['meter','figure','line']


def digest(p):return sha256(p.read_bytes()).hexdigest()


def save(name,obj):
    (OUT/name).write_text(json.dumps(obj,ensure_ascii=False,allow_nan=False,indent=1,
                                    default=lambda x:x.tolist())+'\n')


def prepare():
    voices=defaultdict(list)
    for r in map(json.loads,SOURCE.read_text().splitlines()):
        assert not r['name'].startswith('08_huitieme')
        voices[r['name'],r['segment'],r['voice']].append(r)
    priority_old=json.loads((OLD/'markings.json').read_text())
    groups=json.loads((OLD/'audit.json').read_text())['groups']
    examples=[]
    def match(a,b):
        return a and b and len(a['keys'])==len(b['keys'])==1 and abs(a['t']+a['holds'][0]-b['t'])<1e-5
    for vv in voices.values():
        for i,r in enumerate(vv):
            if len(r['keys'])!=1:continue
            a=vv[i-1] if i and match(vv[i-1],r) else None
            b=vv[i+1] if i+1<len(vv) and match(r,vv[i+1]) else None
            host=r['keys'][0]
            before=a['keys'][0] if a else None
            after=b['keys'][0] if b else None
            step=before is not None and before-host in (1,2)
            suspension_release=bool(step and a['suspension_step'])
            x=priority.describe(host=host,bass=r['bass'],duration=r['d'],signature=r['timesig'],
                beat=r['beat'],style=r['name'],before=before,after=after,
                prev_bass=a['bass'] if a else None,next_bass=b['bass'] if b else None,
                fig=r['fig_active'] or r['fig'],preparation=r['suspension_step'],resolving=suspension_release,
                opening=i==0,ending=i+1==len(vv),close=b is not None and (
                    i+2==len(vv) or vv[i+2]['t']-b['t']-b['holds'][0]>.01),
                arrival=bool(a and (i+1==len(vv) or vv[i+1]['t']-r['t']-r['holds'][0]>.01)),
                bass_motion=bool(r['bass_change']),bridge=bool(r['crossings']))
            prior=grace_prior.predict(priority_old,host,r['bass'],before,after,r['d'],r['strong'])
            examples.append(dict(x=x,marked=int(r['code']!='plain'),label=r['code'],old=1-prior['plain'],
                movement=r['name'],group=r['group'],split=groups[r['group']],voice=r['voice'],
                t=r['t'],mc=r['mc'],beat=r['beat']))
    return examples


def pairs(rows):
    strata=defaultdict(lambda:([],[]))
    for i,r in enumerate(rows):
        key=(r['movement'],r['voice'],round(r['x']['duration'],6))
        strata[key][r['marked']].append(i)
    positive=[];negative=[]
    for no,yes in strata.values():
        if not no or not yes:continue
        positive.extend(np.repeat(yes,len(no)))
        negative.extend(np.tile(no,len(yes)))
    return np.array(positive),np.array(negative),strata


def weights(rows,a):
    g=np.array([rows[i]['group'] for i in a])
    m=np.array([rows[i]['movement'] for i in a])
    per=Counter(m)
    membership=defaultdict(set)
    for k,n in zip(g,m):membership[k].add(n)
    w=np.array([1/(len(membership)*len(membership[k])*per[n]) for k,n in zip(g,m)])
    assert abs(w.sum()-1)<1.e-8
    return w,g,m


def fit_stage(x,offset,w):
    reg=12.
    beta=np.zeros(x.shape[1])
    for j in range(22):
        z=x@beta+offset
        p=1/(1+np.exp(-z))
        hessian=(x.T*(w*p*(1.-p)))@x+reg*np.eye(x.shape[1])
        step=np.linalg.solve(hessian,x.T@(w*(1-p))-reg*beta)
        beta+=step
        if np.max(np.abs(step))<1e-8:break
    assert abs(step).max()<1e-7
    return beta


def fit(data):
    a,b,strata=pairs(data)
    features=[priority.factors(r['x']) for r in data]
    w=weights(data,a)[0]
    model=dict(version='MR05',source='DCMLab Couperin, CC BY-NC-SA 4.0. See SOURCES.md.',
               duration_matched=True)
    offset=np.zeros(len(a))
    for group in STAGES:
        names=sorted({key for f in features for key in f[group]})
        x=np.array([[float(k in f[group]) for k in names] for f in features])
        beta=fit_stage(x[a]-x[b],offset,w*len(data))
        model[group]=dict(zip(names,beta.tolist()))
        offset+=(x@beta)[a]-(x@beta)[b]
    save('positions.json',model)
    model=priority.load(OUT/'positions.json')
    pred=np.array([priority.score(model,r['x'])['total'] for r in data])
    assert np.allclose(pred[a]-pred[b],offset,rtol=0,atol=1.e-10)
    return model


def evaluate(rows,model):
    a,b,strata=pairs(rows)
    w,groups,movements=weights(rows,a)
    scores=[priority.score(model,r['x']) for r in rows]
    def auc(x):
        z=np.round(x[a]-x[b],10)
        return (np.sign(z)+1)/2
    def value(key):return np.array([s[key] for s in scores])
    e={'duration':np.array([r['x']['duration'] for r in rows]),
       'downbeat':np.array([int(r['x']['down']) for r in rows]),
       'mr04':np.array([r['old'] for r in rows]),
       'meter':value('meter'),'meter_and_figure':value('meter')+value('figure'),
       'full':value('total'),'without_meter':value('total')-value('meter'),
       'without_figure':value('total')-value('figure')}
    rng=np.random.default_rng(122205)
    shuffle=[]
    ids=[np.array(no+yes) for no,yes in strata.values() if no and yes]
    for j in range(32):
        ix=np.arange(len(rows))
        for q in ids:ix[q]=rng.permutation(q)
        shuffle.append(float(w@auc(e['full'][ix])))
    def stats(ind):
        y=w*ind
        return {k:round(float(y@auc(z)/y.sum()),6) for k,z in e.items()}
    results=stats(np.ones(len(a)))
    assert results['duration']==.5
    bygroup={k:stats(groups==k) for k in sorted(set(groups))}
    bypiece={k:stats(movements==k) for k in sorted(set(movements))}
    roles=defaultdict(list)
    for i,r in enumerate(rows):
        x=r['x']
        roles[x['role']].append(i)
        for flag in ('preparation','resolving','ending','close','arrival'):
            if x[flag]:roles[flag].append(i)
    def info(idx):
        return dict(sites=len(idx),marked=sum(rows[i]['marked'] for i in idx),
                    movements=len({rows[i]['movement'] for i in idx}),
                    marks=Counter(rows[i]['label'] for i in idx))
    positions=defaultdict(list)
    for i,r in enumerate(rows):
        x=r['x']
        positions[x['style']+' '+x['signature']+' '+x['place']].append(i)
    return dict(eligible=len(rows),marked=sum(r['marked'] for r in rows),pairs=len(a),
        distinct_sites=len(set(a)|set(b)),movements=len(set(r['movement'] for r in rows)),
        movements_paired=len(bypiece),concordance=results,
        shuffled=float(np.mean(shuffle)),by_group=bygroup,by_piece=bypiece,
        functions={k:info(v) for k,v in roles.items()},positions={k:info(v) for k,v in positions.items()})


def main():
    assert not (OUT/'positions.json').exists(),'keep the completed fit'
    rows=prepare()
    sets={s:[r for r in rows if r['split']==s] for s in ['train','dev','test','keyboard']}
    model=fit(sets['train'])
    tests={k:evaluate(v,model) for k,v in sets.items()}
    for k,r in tests.items():print(k,r['eligible'],r['pairs'],r['concordance'],r['shuffled'])
    print(tests['test']['by_group'])
    c=tests['test']['concordance']
    audit=dict(scores=tests,primary_pass=c['full']>max(.5,c['meter']),penalty=12,
               train_iterations_limit=22,shuffle_draws=32,seed=122205,
               inputs={p.name:digest(p) for p in (Path(__file__),Path(priority.__file__),SOURCE,
                          OLD/'markings.json',OUT/'positions.json',OUT/'PLAN.md')})
    save('positions-audit.json',audit)
    with (OUT/'placement.jsonl').open('w') as out:
        for r in rows:
            print(json.dumps(dict(r,scored=priority.score(model,r['x'])),separators=(',',':')),file=out)


if __name__=='__main__':main()
