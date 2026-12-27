"""Passive, single-process tracing on the 13 previously incomplete R038 defaults."""
from copy import deepcopy
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import json,os,sys

for name in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','VECLIB_MAXIMUM_THREADS','OMP_NUM_THREADS'):
    os.environ[name]='1'
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
OUT=ROOT/'local/round039/failures'
PLAYER=ROOT/'local/round038/player-16c2763d2d43'


def sha(x):
    return sha256(x).hexdigest()


def encoded(x):
    return json.dumps(x,sort_keys=True,allow_nan=False,default=lambda v:v.item()).encode()


def pinned(path,checksum):
    data=(ROOT/path).read_bytes()
    assert sha(data)==checksum,path
    return json.loads(data)


def jobs():
    rows=pinned('local/round038/transfer/observations.json','cb394c12595588bad926d89f9aed65bf8bd461766565f8f7c4db4235d445b50a')['results']
    cases=[r for r in rows if r.get('clean') is False]
    assert [r['index'] for r in cases]==[12,34,38,42,49,56,57,60,61,62,82,83,92]
    items=pinned('pretrain/round038/transfer/panel.json','022a568308cfe8266fb4b0ac409961d2f38d2479cba5beb4bbfa671d19e644e6')
    return [(items[r['index']]['cfg'],r) for r in cases]


def enter():
    assert sha(PLAYER.with_suffix('.zip').read_bytes())=='782938bdeb41d9b4dfa7d118158bf5b725aef2a4eae5547788a2d6f9babbe669'
    seal=pinned(PLAYER/'r038/manifest.json','157c6566fe360ff8ad834339a38d169d8103e995c55041cd3c43fd531dcbb28f')
    for file,digest in seal['files'].items():
        assert sha((PLAYER/file).read_bytes())==digest
    os.chdir(PLAYER)
    sys.path.insert(0,str(PLAYER))
    import reader
    assert Path(reader.__file__).parent==PLAYER


def joins(p,slots):
    """Use exact upper contacts, independent of line labels and planner fault fields."""
    from r022.cadence import policy
    import keyaudit,assess10
    notes=keyaudit.decode(assess10.encode(p))[0]
    marks={p['structure'][i]['event']:('V' if (p['structure'][i]['degrees'][3]-p['structure'][i]['b'])%12==4 else 'v')
           for i in slots}
    audit={r['slot']+1:r['faults'] for r in policy.inspect(p,marks)}
    records=[]
    for i in slots:
        a,b=p['structure'][i-1:i+1]
        t,j,z=[round(x*960) for x in (a['t'],b['t'],b['t']+b['d'])]
        root=b['b']%12
        third=(b['degrees'][3]-root)%12
        step={0:0,5:third-5,10:-3}
        old=list(a['voicing'])
        want=[m+step[(m-root)%12] for m in old]
        actual=list(b['voicing'])
        held,=[m for m in old if m%12==root]
        crossing=[m for x,y,m,h in notes if h==2 and x<j<y]
        active=[m for x,y,m,h in notes if h==2 and x<=j+(z-j)//5<y]
        near=[[x-j,y-j,m] for x,y,m,h in notes if h==2 and y>=j and x<=j+(z-j)//5]
        pcs={(m-root)%12 for m in active}
        errors=[]
        if not any(x==j and m==b['b'] and h==0 for x,y,m,h in notes):errors.append('bass')
        if actual!=want:errors.append('ranks')
        if held not in crossing:errors.append('tie')
        if third not in pcs or 7-third in pcs:errors.append('third')
        weak=[]
        for m,n in zip(old,want,strict=True):
            if m==held:continue
            for pitch,start,end in ((m,t,j),(n,j,z)):
                cov=sum(max(0,min(y,end)-max(start,x)) for x,y,k,h in notes if h==2 and pitch==k)
                if 5*cov<end-start:
                    weak.append([pitch,start,cov,end-start])
        if weak:errors.append('coverage')
        records.append(dict(slot=i,tick=j,source=old,destination=actual,wanted=want,held=held,
            crossing=crossing,near=near,weak=weak,errors=errors,detected=audit[i]))
    return records


def diff(base,p,cut):
    import keyaudit,assess10
    def contact(a):
        return (round(a['on']*960),round(a['end']*960),a['m'],a['hand'],a['bass'])
    def prior(piece):
        return [a for a in piece['actions'] if a['hand']=='L' or round(a['on']*960)<cut]
    a,b=prior(base),prior(p)
    left=lambda rows:[contact(x) for x in rows if x['hand']=='L']
    earlier=lambda rows:[contact(x) for x in rows if x['hand']=='R']
    old=set(map(contact,a))
    new=set(map(contact,b))
    delta=sorted(old^new)
    r=dict(cut=cut,left=left(a)==left(b),right=earlier(a)==earlier(b),rows=a==b,
        clock=keyaudit.decode(assess10.encode(base))[1:]==keyaudit.decode(assess10.encode(p))[1:],
        removed=sorted(old-new)[:3],added=sorted(new-old)[:3])
    if delta:
        t=delta[0][0]
        r['slot']=max(i for i,s in enumerate(base['structure']) if round(s['t']*960)<=t)
    elif a!=b:
        r['metadata']=next(([x,y] for x,y in zip(a,b) if x!=y),None)
    for i,(x,y) in enumerate(zip(base['structure'],p['structure'],strict=True)):
        if x!=y:
            r['first_score']=[i,x['voicing'],y['voicing']]
            break
    return r


def bound(base,trial,d,attempt):
    """Re-run proof on an unchanged proposal at the first changed slot or earlier."""
    from r028 import ground28
    from r025.anticipate.anticipate25 import commitments
    import keyaudit,legacy06,mr09,substitution15
    q=trial
    threshold=d['earlier']
    old=keyaudit.decode(legacy06.encode(base))
    new=keyaudit.decode(legacy06.encode(q))
    assert old[1:]==new[1:]
    now=keyaudit.clock(old[1])
    def contacts(raw):
        return {(x,p,h):y for x,y,p,h in raw[0] if x<threshold or h!=2}
    a,b=contacts(old),contacts(new)
    delta=sorted(k for k in set(a)|set(b) if a.get(k)!=b.get(k))
    origin=next(i for i,s in enumerate(base['structure']) if round(s['t']*960)==d['start'])
    i=next(i for i,s in enumerate(base['structure']) if round(s['t']*960)==threshold)
    def slot(t):
        return max(j for j,s in enumerate(base['structure']) if round(s['t']*960)<=t)
    def details(k):
        x,p,h=k
        def pick(piece):
            hit=next((v for v in piece['actions'] if round(v['on']*960)==x and v['m']==p and
                 h==(0 if v['bass'] else 2 if v['hand']=='R' else 1)),None)
            return [hit['kind'],hit['through']] if hit else None
        return dict(tick=x,pitch=p,track=h,old=a.get(k),new=b.get(k),slot=slot(x),old_kind=pick(base),new_kind=pick(q))
    out=dict(count=len(delta),changes=[details(k) for k in delta[:4]],approach=origin,
             cut_slot=i,original_cycle=base['structure'][origin]['cycle'],tries=[])
    if not delta:
        out['kind']='metadata'
    elif any(k[-1]!=2 for k in delta):
        out['kind']='left'
    elif len(delta)==1 and delta[0] in a and delta[0] in b:
        key=delta[0]
        out.update(kind='lengthened' if a[key]<b[key] else 'shortened',
            release_ms=round((now(b[key])-now(a[key]))/960000,3),still_down=min(a[key],b[key])>threshold,
            literal_root=key[1]==next(r['held'] for r in d['base'] if r['slot']==origin+1))
    else:
        out['kind']='upper attacks'
    score=next((j for j,(s,t) in enumerate(zip(base['structure'],q['structure'])) if s!=t),i)
    latest=min([i,score]+[slot(k[0]) for k in delta if k[-1]==2])
    for j in range(latest,-1,-1):
        cut=round(base['structure'][j]['t']*960)
        record=dict(slot=j,tick=cut,slots_before=origin-j,cycle=base['structure'][j]['cycle'])
        out['tries'].append(record)
        copy=deepcopy(q)
        try:ground28.prove(base,copy,cut,attempt['muted'])
        except (ValueError,AssertionError) as exc:
            record['refused']=str(exc) or type(exc).__name__
            if out['kind']=='left' and j:
                # A changed left note is protected even from the first attack.
                continue
        else:
            data=legacy06.encode(copy)
            assert keyaudit.decode(data)==new
            assert commitments(base,cut)==commitments(copy,cut)
            assert substitution15.verify(*new,copy['fingering']['assignments'])
            legacy06._check(copy,data,copy['mr06']['exercise'],{})
            assert mr09.verify(copy,new)==copy['mr09']['joined']
            record.update(pinned=len(commitments(copy,cut)),passed=True)
            break
    return out


def brief(exc):
    if exc.args[:1]==('No verified reading',):
        return [{k:v for k,v in a.items() if k in ('stage','reason','weak','mode','sha256')} for a in exc.args[1]]
    return str(exc)[:300]


def run(cfg,expected):
    import keyaudit,reader,grips04,legacy06,substitution15
    from r028 import ground28 as g
    from r036 import prepare36
    idx=expected['index']
    ids=[r['slot'] for r in expected['slots']]
    d=dict(index=idx,design=expected['design'],degree=expected['degree'],seed=cfg['seed'],
           instrument=cfg['instrument'],attempts=[],proofs=[])
    originals=(g.plan,g.reserve,g.handle,g.prove,g.constrain,grips04.perform,legacy06._check)
    plan,reserve,handle,prove,constrain,perform,check=originals
    table={}
    candidates=[]
    previous=[]
    attempt=None
    proof=None
    current=None
    def render(*args,**kwargs):
        nonlocal current
        current=dict(reservations=[])
        attempt['renders'].append(current)
        try:
            obj=perform(*args,**kwargs)
            current['completed']=True
            return obj
        except Exception as exc:
            current['exception']=brief(exc)
            raise
    def validator(piece,midi,uid,log):
        try:
            return check(piece,midi,uid,log)
        except Exception as exc:
            current['rejection']=dict(stage=log['stage'],reason=brief(exc),weak=log.get('weak'))
            current['joins']=joins(piece,ids)
            raise
    def reserved(e,i,row,protect):
        root=row['local_pc']
        step={0:0,5:-1 if row['degree']=='V' else -2,10:-3}
        src=e.path[i]
        target=tuple(k+step[(k-root)%12] for k in src)
        record=dict(slot=i,source=src,previous=e.path[i+1],wanted=target)
        current['reservations'].append(record)
        try:
            held=reserve(e,i,row,protect)
        except Exception as exc:
            layers,edges,_=e.graph
            record['refusal']=brief(exc)
            record['in_layer']=target in layers[i+1]
            if target in layers[i+1]:
                record['edge']=float(edges[i][layers[i].index(src),layers[i+1].index(target)])
            raise
        record.update(held=held,grip=e.path[i+1])
        return held
    def solve(job,respond):
        nonlocal attempt
        attempt=dict(number=len(d['attempts']),muted=job['config']['rh_options']['omit'],renders=[])
        d['attempts'].append(attempt)
        try:
            with patch.object(grips04,'perform',render),patch.object(legacy06,'_check',validator):
                result=handle(job,respond)
        except Exception as exc:
            attempt['error']=brief(exc)
            raise
        candidates.append((result,attempt))
        table[id(result)]=attempt['number']
        attempt['joins']=joins(result,ids)
        attempt['midi']=result['round022']['sha256']
        return result
    def observer(frame,event,arg):
        if frame.f_code!=constrain.__code__:return None
        frame.f_trace_lines=False
        if event=='return':
            proof['witness']=bool(arg)
            if not arg:
                vals=frame.f_locals
                r=dict(line=frame.f_lineno)
                if 'future' in vals and not vals['future']:
                    r['at']=vals['segments'][vals['j']]
                    r['live']=[vals['segments'][k] for k in vals['live']]
                    r['states']=len(vals['states'])
                proof['stopped']=r
        return observer
    def observed(*args):
        prior=sys.gettrace()
        sys.settrace(observer)
        try:return constrain(*args)
        finally:sys.settrace(prior)
    def witness(base,p,cut,muted):
        nonlocal proof
        proof=diff(base,p,cut)
        proof.update(attempt=table[id(p)],earlier=cut!=d['start'])
        d['proofs'].append(proof)
        try:
            value=prove(base,p,cut,muted)
            proof['passed']=True
            return value
        except Exception as exc:
            proof['failed']=brief(exc)
            raise
    def study(base,packet,respond):
        previous.append(deepcopy(base))
        d['base']=joins(base,ids)
        d['original_midi']=base['round022']['sha256']
        issues=[r for r in d['base'] if r['detected']]
        if issues:
            i=issues[0]['slot']-1
            d['start']=round(960*base['structure'][i]['t'])
            d['earlier']=prepare36.boundary(base,i)
        return plan(base,packet,respond)
    with ExitStack() as stack:
        for name,f in [('plan',study),('reserve',reserved),('handle',solve),('prove',witness),('constrain',observed)]:
            stack.enter_context(patch.object(g,name,f))
        p=reader.chains(**cfg)
    assert originals==(g.plan,g.reserve,g.handle,g.prove,g.constrain,grips04.perform,legacy06._check)
    midi=reader.verified38(p)
    raw=keyaudit.decode(midi)
    for k,obj in (('fingers',p['fingering']['assignments']),('clock',raw[1]),('structure',p['structure'])):
        assert sha(encoded(obj))==expected[k],(idx,k)
    assert sha(midi)==expected['midi'] and substitution15.verify(*raw,p['fingering']['assignments'])
    d['midi']=sha(midi)
    d['observed']=joins(p,ids)
    assert [r['errors'] for r in d['observed']]==[r['errors'] for r in expected['slots']]
    d['planner']=p['round024'].get('ground28')
    for trial,attempt in candidates:
        attempt['bound']=bound(previous[0],trial,d,attempt)
    assert reader.verified38(p)==midi
    return d


def main():
    items=jobs()
    enter()
    OUT.mkdir(parents=True,exist_ok=True)
    for cfg,saved in items:
        result=run(cfg,saved)
        (OUT/f"{saved['index']}.json").write_bytes(encoded(result))
        print(saved['index'],[(v['bound']['kind'],v['bound']['tries'][-1]) for v in result['attempts'] if 'bound' in v],flush=True)


if __name__=='__main__':
    main()
