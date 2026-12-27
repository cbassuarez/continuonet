"""Retrospective feasibility only. Observe and replay the sealed guard's own proposals."""
from hashlib import sha256
from pathlib import Path
import json
import os
import sys
for k in ('VECLIB_MAXIMUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):
    os.environ[k]='1'
HERE=Path(__file__).resolve().parent
R=HERE.parent
OUT=HERE.parents[2]/'local/round028'
PLAYER=OUT/'player-63e9d31926b2'
def load(path):return json.loads(path.read_bytes())
CHECK=load(R/'checks.json')
assert __debug__ and sha256(PLAYER.with_suffix('.zip').read_bytes()).hexdigest()==CHECK['archive']
manifest=load(PLAYER/'r028/manifest.json')
assert all(sha256((PLAYER/k).read_bytes()).hexdigest()==v for k,v in manifest['files'].items())
os.chdir(PLAYER)
sys.path[:0]=[str(PLAYER),str(R)]
import reader,keyaudit,substitution15,fingers15,legacy06,mr09,overlap
from r028 import ground28 as g
from r024.physical import physical24
from r022.cadence import policy


def cases():
    live=load(R/'whole.json')['matched']['major']['winners'][0]
    cfg=live['config'].copy()
    assert cfg.pop('tries')==4 and cfg.pop('silent')==[] and cfg['seed']==470812
    yield 'whole',cfg,live['sha256']
    old=load(OUT/'test-reserved.json')['rows']
    indices=[i for i,d in enumerate(old) if any(r['reason']=='Earlier finger'
             for r in d.get('details',{}).get('ground28',{}).get('refusals',()))
             and not d['details']['ground28']['selected']]
    assert indices==[24,25,36,37,86,88,95]
    for i in indices:yield str(i),load(R/'frozen.json')['test'][i]['cfg'],old[i]['midi']


def observe(cfg,pin):
    proposals=[]
    def note(frame,event,arg):
        if event=='call' and frame.f_code is g.prove.__code__:
            proposals.append(frame.f_locals.copy())
    old=sys.gettrace()
    try:
        sys.settrace(note)
        outcome=reader.chains(**cfg)
    finally:
        sys.settrace(old)
    assert sha256(reader.verified28(outcome)).hexdigest()==pin
    audit=outcome['round024']['ground28']
    assert not audit['selected'] and audit['source']==pin and len(audit['refusals'])<=3
    for row in proposals:
        assert sha256(legacy06.encode(row['base'])).hexdigest()==pin
        try:
            g.prove(**row)
        except ValueError as e:
            row['reason']=str(e)
        else:
            raise AssertionError('Native refusal not reproduced')
    assert [r['reason'] for r in proposals]==[r['reason'] for r in audit['refusals']
             if r['reason'] in ('Earlier finger','Earlier action or left hand')]
    return proposals,audit


def key(r):return r['tick'],r['end'],r['pitch'],r['track']
def finger(p):return p['fingering']['assignments']
def replace(p,rows):return dict(p,fingering=dict(p['fingering'],assignments=rows))
def raw(p):return keyaudit.decode(legacy06.encode(p))
def transfers(rows):return {key(r):r['transfer'] for r in rows if 'transfer' in r}


def graph(rows,clock):
    segments=[]
    for i,r in enumerate(rows):
        a,b,m,h=key(r)
        if h!=2:continue
        tr=r.get('transfer')
        if tr:
            x,y=tr['fingers']
            segments.extend([((a,tr['end'],m,h),i,x),((tr['start'],b,m,h),i,y)])
        else:segments.append(((a,b,m,h),i,r['finger']))
    segments.sort()
    edges,last=fingers15._graph([s for s,i,f in segments],clock,960000,1)
    return segments,edges,last


def solve(rows,clock,lo,cut,old=None):
    # Coordinates before the approach come from the accepted source. Transfers
    # are fixed pairs. For the stricter check add restrictions from every frozen
    # finger of the old continuation to the same editable prefix variables.
    mutable={key(r):set(fingers15.FINGERS) for r in rows if r['track']==2 and
             lo<=r['tick']<cut and 'transfer' not in r}
    if old is not None:
        seg,edges,_=graph(old,clock)
        for j,links in enumerate(edges):
            _,idx,g0=seg[j]
            b=key(old[idx])
            for i,rule in links:
                _,num,f=seg[i]
                a=key(old[num])
                if a in mutable and b not in mutable:
                    mutable[a]&={h for h in fingers15.FINGERS if rule[h][g0]>=0}
                if b in mutable and a not in mutable:
                    mutable[b]&={h for h in fingers15.FINGERS if rule[f][h]>=0}
    seg,edges,last=graph(rows,clock)
    live=[]
    states={(): (0,0,0,())}
    effort=0
    for j,(s,owner,original) in enumerate(seg):
        r=rows[owner]
        allowed=mutable.get(key(r),(original,))
        if r['tick']>=cut and 'transfer' not in r:
            allowed=fingers15.FINGERS
        links=[(live.index(i),matrix) for i,matrix in edges[j] if seg[i][1]!=owner]
        keep=[i for i,v in enumerate(live) if last[v]>j]
        future={}
        for state,(before,after,cost,path) in states.items():
            prefix=tuple(state[i] for i in keep)
            for f in sorted(allowed):
                effort+=1
                if effort>100000:raise RuntimeError('Step budget')
                costs=[matrix[state[i]][f] for i,matrix in links]
                if min(costs,default=0)<0:continue
                token=prefix+(f,) if last[j]>j else prefix
                candidate=(before+int(f!=original and r['tick']<cut),after+int(f!=original and r['tick']>=cut),
                           cost+sum(costs),path+(f,))
                if token not in future or candidate<future[token]:future[token]=candidate
        if not future:return None
        if len(future)>4096:raise RuntimeError('State budget')
        live=[live[i] for i in keep]
        if last[j]>j:live.append(j)
        states=future
    result=list(rows)
    for (_,i,f),g1 in zip(seg,states[()][-1],strict=True):
        if f!=g1:
            assert 'transfer' not in rows[i]
            result[i]=dict(rows[i],finger=g1)
    return result


def metrics(p,decoded,marks):
    notes,t,ppq=decoded
    time=keyaudit.clock(t)
    data=[]
    for i,mark in sorted(marks.items()):
        a,b=p['structure'][i:i+2]
        lo,cut,end=[round(q*ppq) for q in (a['t'],b['t'],b['t']+b['d'])]
        u,v=a['voicing'],b['voicing']
        held=next(m for m in u if m%12==mark['local_pc'])
        crossing=[(x,y,m) for x,y,m,h in notes if h==2 and m==held and x<cut<y]
        steps={0:0,5:-1 if mark['degree']=='V' else -2,10:-3}
        ranked=tuple(m+steps[(m-mark['local_pc'])%12] for m in u)==tuple(v)
        ms=None
        if len(crossing)==1 and held in v and ranked:
            ms=[overlap.longest(notes,x,y,grip,bass,crossing[0],time)/(1000*ppq)
                 for x,y,grip,bass in [(lo,cut,u,a['b']),(cut,end,v,b['b'])]]
        right=[(x,y,m) for x,y,m,h in notes if h==2 and x<cut and y>lo]
        data.append(dict(slot=i,held=held,cross=len(crossing),ranked=ranked,
            ms=None if ms is None else [round(q,5) for q in ms],
            any=bool(ms and min(ms)>0),ms80=bool(ms and min(ms)>=80),ms150=bool(ms and min(ms)>=150),
            contacts=len(right),extra=sum(m not in u and x>=lo for x,y,m in right)))
    return data


def propose(base,trial,start,omit,lo,strict):
    x=raw(base)
    y=raw(trial)
    assert x[1:]==y[1:] and y[2]==960
    original=finger(base)
    fixed={key(r):r for r in original if r['track']!=2 or r['tick']<start}
    rows=[fixed[key(r)] if r['track']!=2 or r['tick']<start else r for r in finger(trial)]
    result=solve(rows,keyaudit.clock(y[1]),lo,start,original if strict else None)
    if result is None:return dict(status='no assignment')
    if not substitution15.verify(*y,result):return dict(status='failed assignment verification')
    new={key(r):r for r in result if r['track']!=2 or r['tick']<start}
    assert set(fixed)==set(new)
    changes=[]
    for k in sorted(fixed):
        a,b=fixed[k],new[k]
        if a==b:continue
        assert a['track']==2 and lo<=a['tick']<start and 'transfer' not in a
        assert dict(a,finger=b['finger'])==b
        changes.append([a['tick'],a['pitch'],a['finger'],b['finger']])
    assert changes and transfers(rows)==transfers(result)
    planned=replace(base,[new.get(key(r),r) for r in original])
    compatible=substitution15.verify(*x,finger(planned))
    assert not strict or compatible
    candidate=replace(trial,result)
    # The sealed guard must accept this prepared reference at the original
    # cutoff, re-pinning the chosen fingers, without editing our witness.
    g.prove(planned,candidate,start,omit)
    assert finger(candidate)==result
    # Keep the original reference as a negative control even after finding the
    # new full assignment. The recording alone cannot pass the earlier guard.
    try:
        g.prove(base,dict(candidate),start,omit)
    except ValueError as exc:
        assert str(exc)=='Earlier finger'
    else:
        raise AssertionError('Reference no longer rejects the same sound')
    assert g.commitments(base,lo)==g.commitments(candidate,lo)
    assert g.commitments(planned,start)==g.commitments(candidate,start)
    assert transfers(finger(planned))==transfers(original)
    assert legacy06.encode(candidate)==legacy06.encode(trial)
    assert [r for r in x[0] if r[0]<start or r[3]!=2]==[r for r in y[0] if r[0]<start or r[3]!=2]
    assert keyaudit.scan(*y)['passed'] and substitution15.verify(*y,result)
    legacy06._check(candidate,legacy06.encode(candidate),candidate['mr06']['exercise'],{})
    mr09.verify(candidate,y)
    summary=physical24.analyze(candidate,y)['summary']
    assert not summary['missing'] and not summary['unresolved_exact']
    marks=g.written(base,{})
    assert not any(r['faults'] for r in policy.inspect(candidate,{r['event']:r['degree'] for r in marks.values()}))
    proof=metrics(candidate,y,marks)
    assert all(r['cross']==1 and r['ranked'] for r in proof)
    cutoff=max(round((base['structure'][i+1]['t']+base['structure'][i+1]['d'])*960) for i in marks)
    def ending(notes):return [(a,b,m) for a,b,m,h in notes if h==2 and b>cutoff]
    return dict(status='verified',edits=changes,pinned=len(g.commitments(base,lo)),
       also_valid_original=compatible,all_transfers=transfers(result)==transfers(original),
       transfers=[len(transfers(original)),len(transfers(result))],
       changed_future_fingers=sum(a!=b for a,b in zip(result,rows,strict=True) if a['tick']>=start),
       contacts=[len(x[0]),len(y[0])],finish_changed=(ending(x[0])!=ending(y[0])
          if cutoff<round(base['length']*960) else None),
       overlap=proof,all80=all(v['ms80'] for v in proof),all150=all(v['ms150'] for v in proof),
       midi=sha256(legacy06.encode(candidate)).hexdigest())


def investigate(cfg,pin):
    proposals,audit=observe(cfg,pin)
    first=audit['faults'][0]['slot']
    base=proposals[0]['base']
    onset=base['structure'][first]['event']
    lo=round(base['bass'][onset-1][1]*960)
    cut=round(base['bass'][onset][1]*960)
    report=dict(incumbent=pin,configuration=cfg,refusals=audit['refusals'],
          slot=first,window=[lo,cut],baseline=metrics(base,raw(base),g.written(base,{})),attempts=[])
    for q in proposals:
        if q['reason']!='Earlier finger':continue
        assert q['start']==cut
        arguments={k:q[k] for k in ('base','trial','start','omit')}
        attempt=dict(omit=sorted(q['omit']))
        for label,strict in [('prospective',False),('dual',True)]:
            attempt[label]=propose(**arguments,lo=lo,strict=strict)
        report['attempts'].append(attempt)
    # Select the earliest offer passing each criterion in the sealed order.
    # Replay data for all of the already-observed native offers remain available.
    report['first']={}
    for mode in ('prospective','dual','strict'):
        for j,attempt in enumerate(report['attempts']):
            row=attempt['prospective' if mode=='prospective' else 'dual']
            if row['status']=='verified' and (mode!='strict' or row['all_transfers']):
                report['first'][mode]=j
                break
    return report


def main():
    rows={}
    for name,cfg,pin in cases():
        data=investigate(cfg,pin)
        rows[name]=data
        print(name,[(r['omit'],[(r[j]['status'],r[j].get('edits'),r[j].get('all_transfers'),r[j].get('all80'))
                       for j in ('prospective','dual')]) for r in data['attempts']],flush=True)
    passed={mode:[k for k,r in rows.items() if mode in r['first']]
            for mode in ('prospective','dual','strict')}
    result=dict(archive=CHECK['archive'],plan=sha256((HERE/'PLAN.md').read_bytes()).hexdigest(),
                cases=rows,passed=passed)
    (HERE/'results.json').write_text(json.dumps(result,sort_keys=True,separators=(',',':'),default=lambda v:v.item())+'\n')


if __name__=='__main__':
    main()
