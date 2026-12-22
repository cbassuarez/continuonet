"""MR04. A conditional prior for printed Couperin markings.

predict uses only standard Python. The optional fitting entry point needs NumPy
and the original archive, and writes only in local/rhythm/micro-04/prior.
See player/SOURCES.md, V20, for digital edition credits and adaptation terms.
"""
import math

CLASSES=('plain','lean','slide','bite','shake','turn')


def features(host,bass,before,after,quarters,accent):
    """Absolute MIDI keys, duration in quarters, and a known downbeat flag.

    After is a planned pitch. A missing flank carries no interval direction.
    """
    def clip(x): return max(-2.,min(2.,x))
    def flank(d):
        if d is None:
            return [1.,0.,0.,0.,0.,0.,0.]
        return [0.,d==0,1<=d<=2,-2<=d<=-1,abs(d)==1,3<=abs(d)<=4,clip(d/5.)]
    def interval(a,b):
        return None if a is None or b is None else int(b)-int(a)
    x=interval(before,host)
    y=interval(host,after)
    z=interval(bass,host)
    pc=None if z is None else z%12
    t=clip(math.log2(max(1./32,float(quarters) if quarters is not None else 1.)))
    strong=bool(accent)
    product=(x or 0)*(y or 0)
    return [1.,t,t*t,t<-.5,t>.5,strong,t*strong,
            0. if host is None else clip((host-72)/12),z is None,
            pc==0,pc in (3,4),pc==7,pc in (8,9),pc in (10,11),pc in (2,5),
            *flank(x),*flank(y),product<0,product>0,
            x is not None and x!=0 and x==-y if y is not None else False,
            t*(y in (-2,-1)),t*(x in (1,2)),strong and y in (-1,-2)]


def predict(model, host, bass, before, after, quarters, accent):
    """Positive raw probabilities, without opportunity or execution rules."""
    f=features(host,bass,before,after,quarters,accent)
    logits=[sum(v*x for v,x in zip(w,f,strict=True)) for w in model['weights']]
    offset=max(logits)
    scores=[math.exp(x-offset) for x in logits]
    total=sum(scores)
    return {name:x/total for name,x in zip(model['classes'],scores,strict=True)}


def label(r):
    if len(r['keys'])!=1:
        return None,'multiple_fresh_keys'
    code=r['code']
    if code!='grace':
        if code=='other':
            assert r['art']=='ornamentPrecompSlide'
        return dict(plain='plain',short_trill='shake',mordent='bite',
                    turn='turn',other='slide')[code],code
    host=r['keys'][0]
    line=r['gkeys']+[host]
    steps=[b-a for a,b in zip(line,line[1:])]
    if not steps:
        return None,'after_only'
    if 0 in steps:
        return None,'repeated_pitch'
    if len(steps)==1:
        return 'lean','single_preparation'
    if len(steps)==2 and line[0]==host:
        return 'bite','written_return'
    if all(s>0 for s in steps) or all(s<0 for s in steps):
        return 'slide','multiple_preparation'
    return None,'unclassified'


def train():
    from collections import Counter,defaultdict
    from hashlib import sha256
    import json
    from pathlib import Path
    import numpy as np

    root=Path(__file__).resolve().parents[2]
    src=root/'local/work/signs20'
    out=root/'local/rhythm/micro-04/prior'
    out.mkdir(parents=True,exist_ok=True)
    def digest(path): return sha256(path.read_bytes()).hexdigest()
    def write(name,obj):
        (out/name).write_text(json.dumps(obj,ensure_ascii=False,indent=1,allow_nan=False)+'\n')
    manifest=json.loads((src/'summary.json').read_text())
    assert digest(src/'summary.json')=='7a78534c0e1df2b317e027a13fe49062f3211867e31b8cc6da81d17a93263a45'
    assert digest(src/'signs.json')==manifest['sha256']
    for name in ('clavecin','concerts'):
        assert digest(src.parent/'v20/corpus20'/(name+'.zip'))==manifest['files'][name]['sha256']
    tracks=json.loads((src/'signs.json').read_text())
    assert len(tracks)==100 and sum(len(t['rows']) for t in tracks)==20140
    assert manifest['counts']['xml_matches']==22056

    split={f'c{i:02}':'train' if i<=10 else 'dev' if i<=12 else 'test' for i in range(1,15)}
    split.update(parnasse='test',clavecin='keyboard')
    rows=[]
    exclusions=defaultdict(Counter)
    origins=defaultdict(Counter)
    reserved=[]
    for track in tracks:
        name,g=track['name'],track['group']
        if name.startswith('08_huitieme_'):
            reserved.append(name)
            continue
        voices=defaultdict(list)
        for r in track['rows']:
            voices[r['voice']].append(r)
        def joined(a,b):
            return (a['volta']==b['volta'] and len(a['keys'])==len(b['keys'])==1 and
                    abs(a['t']+a['holds'][0]-b['t'])<1.e-6)
        for vv in voices.values():
            for i,r in enumerate(vv):
                y,reason=label(r)
                s=split[g]
                if y is None:
                    exclusions[s][reason]+=1
                    continue
                origins[s][reason]+=1
                before=vv[i-1]['keys'][0] if i and joined(vv[i-1],r) else None
                after=vv[i+1]['keys'][0] if i+1<len(vv) and joined(r,vv[i+1]) else None
                args=(r['keys'][0],r['bass'],before,after,r['d'],bool(r['strong']))
                rows.append((g,name,s,args,CLASSES.index(y)))
    assert reserved==['08_huitieme_prelude']
    train_rows=[r for r in rows if r[2]=='train']
    def weight(data):
        c=Counter(r[0] for r in data)
        return np.array([1./(len(c)*c[r[0]]) for r in data])
    def design(data):
        return np.asarray([features(*r[3]) for r in data],float)
    def labels(data):
        return np.asarray([r[4] for r in data])
    def softmax(x):
        e=np.exp(x-x.max(axis=1,keepdims=True))
        return e/e.sum(axis=1,keepdims=True)

    x=design(train_rows)
    y=np.eye(len(CLASSES))[labels(train_rows)]
    mass=weight(train_rows)
    freq=mass@y
    assert min(freq)>0
    w=mass*len(train_rows)
    # Plain is the reference category. One fixed regularized multinomial fit.
    k,m=len(CLASSES)-1,x.shape[1]
    beta=np.zeros((k,m))
    beta[:,0]=np.log(freq[1:]/freq[0])
    penalty=np.array([0.]+[12.]*(m-1))
    for iteration in range(24):
        p=softmax(np.column_stack((np.zeros(len(x)),x@beta.T)))[:,1:]
        grad=((y[:,1:]-p)*w[:,None]).T@x-beta*penalty
        hessian=np.diag(np.tile(penalty,k))
        for a in range(k):
            for b in range(a+1):
                block=x.T@((w*p[:,a]*((a==b)-p[:,b]))[:,None]*x)
                u,v=slice(a*m,(a+1)*m),slice(b*m,(b+1)*m)
                hessian[u,v]+=block
                if a!=b:
                    hessian[v,u]+=block.T
        step=np.linalg.solve(hessian,grad.ravel()).reshape(beta.shape)
        beta+=step
        if abs(step).max()<1e-9:
            break
    assert abs(step).max()<1e-8
    model=dict(version='MR04',classes=CLASSES,weights=np.vstack((np.zeros(m),beta)).tolist(),
               frequency=dict(zip(CLASSES,freq.tolist())),
               source='DCMLab Couperin editions, printed markings. CC BY-NC-SA 4.0. See player/SOURCES.md.')
    write('markings.json',model)
    model=json.loads((out/'markings.json').read_text())
    rng=np.random.default_rng(122204)

    def evaluate(data):
        p=np.asarray([list(predict(model,*r[3]).values()) for r in data])
        assert np.allclose(p,softmax(design(data)@np.asarray(model['weights']).T),atol=1e-12,rtol=0.)
        assert (p>0).all() and np.allclose(p.sum(axis=1),1.)
        w=weight(data)
        y=labels(data)
        i=np.arange(len(y))
        missing=np.asarray([list(predict(model,*(r[3][:3]+(None,)+r[3][4:])).values()) for r in data])
        def nll(q): return -np.log(q[i,y])
        loss=nll(p)
        null=-np.log(freq[y])
        by_group={}
        idx=defaultdict(list)
        for j,r in enumerate(data):
            idx[r[1]].append(j)
        for g in sorted({r[0] for r in data}):
            mask=np.array([r[0]==g for r in data])
            by_group[g]=float(np.mean(loss[mask]-null[mask]))
        # Shuffle full forecasts within each movement, preserving local mix.
        shuffles=[]
        for _ in range(64):
            indices=i.copy()
            for ids in idx.values():
                indices[ids]=rng.permutation(ids)
            shuffles.append(float(w@nll(p[indices])))
        return dict(n=len(data),movements=len(idx),counts=Counter(CLASSES[v] for v in y),
            loss=dict(fitted=float(w@loss),frequency=float(w@null),
                      shuffle=float(np.mean(shuffles)),without_after=float(w@nll(missing))),
            delta_by_group=by_group,observed=dict(zip(CLASSES,(w@np.eye(len(CLASSES))[y]).tolist())),
            predicted=dict(zip(CLASSES,(w@p).tolist())),
            per_class_delta={name:float(np.mean((loss-null)[y==j])) for j,name in enumerate(CLASSES)
                             if (y==j).any()})
    train_signatures={r[3] for r in train_rows}
    groups={s:[r for r in rows if r[2]==s] for s in ('train','dev','test','keyboard')}
    groups['novel_test']=[r for r in groups['test'] if r[3] not in train_signatures]
    scores={s:evaluate(rr) for s,rr in groups.items()}
    for s,result in scores.items():
        print(s,result['counts'],result['loss'],result['delta_by_group'])
    write('audit.json',dict(scores=scores,origins=origins,excluded=exclusions,reserved=reserved,
        sources=manifest['files'],observations=manifest['sha256'],model=digest(out/'markings.json'),
        script=digest(Path(__file__)),groups=split,iterations=iteration+1,penalty=12,seed=122204,
        notes=[
            'Predict the primary written marking at a fresh unambiguous single-key opportunity. No part, voice, work or player identity as a feature. Marked and plain examples come from the same 99 movements. The entire eighth prelude stays reserved.',
            'Priority is the last explicit ornament subtype. Short trill maps to shake, mordent to bite, turn to turn, precomposed slide to slide. Otherwise a single written preparation maps to lean, a two-note return to bite, a monotonic multi-note preparation to slide. These are proxies. They do not measure rates, timing or deliberate omissions in performance.',
            'Missing flanks include rests, changes of ending, ambiguous chords and boundaries. Link immediate contiguous attacks only in the same written voice with ties respected. Use the notated duration at the attack and a planned next pitch. Simultaneous voices supply no prior decisions.',
            'Collection-balanced log loss in nats. Frequency is the balanced training frequency. Shuffle is the mean of 64 within-movement forecast permutations. Without_after masks planned continuation without refitting. Novel_test excludes exact six-input tuples encountered during fitting. Per-class deltas are unweighted event means.',
            'Sources and license in player/SOURCES.md under V20. The concert sources include ensemble lines. Transfer to a keyboard continuo performance is unverified. Earlier components in this project have seen some of these materials.'
        ]))


if __name__=='__main__':
    train()
