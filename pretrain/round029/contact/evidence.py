"""Measure candidate calls only. Verify each emitted witness separately."""
from pathlib import Path
from collections import Counter
from hashlib import sha256
from copy import deepcopy
import json,sys,time,statistics

HERE=Path(__file__).resolve().parent
OLD=HERE.parents[1]/'round028/stream'
sys.path[:0]=[str(HERE),str(OLD)]
from material import pair,PANEL,LOCK,handoff as h
from study import substitution15,keyaudit,note,fingerprint,decode,MS
import contact29

PLAN='7070322b7a0dd78bfa7cc0a177a76b6d1f6b1dba4bf4549dc21299b4c196cbd6'
REF='a4833a14072acdb7e0e578366d011e073dc228aabec7369e646d1f1d30a15ab9'
assert __debug__
assert sha256((HERE/'PLAN.md').read_bytes()).hexdigest()==PLAN
old=h.read(OLD/'results.json',REF)
clocks={'first':[],'second':[]}


def report_time(values):
    return {k:round(v/1e6,4) for k,v in dict(median=statistics.median(values),max=max(values),
           p95=sorted(values)[-max(1,len(values)//20+1)]).items()}


def verify(p,s,q,limit):
    assert q is not None
    a=len(p['rows']) if p else 0
    rows=q['rows']
    data=decode(rows,q['tempo'])
    assert keyaudit.scan(*data)['passed'] and substitution15.verify(*data,rows)
    assert h.physical(rows,q['tempo'])
    assert type(q['pause_ms']) is int and 0<=q['pause_ms']<=limit
    assert q['cut']==q['start']+s['cut'] and len(rows)==a+len(s['rows'])
    clock=keyaudit.clock(q['tempo'])
    if p:
        t=keyaudit.clock(p['tempo'])
        assert q['tempo'][:len(p['tempo'])]==p['tempo'] and rows[:a]==p['rows']
        assert clock(q['start'])-t(p['cut'])==q['pause_ms']*MS
        assert h.clockrows(rows[:a],clock)==h.clockrows(p['rows'],t)
    else:
        assert q['pause_ms']==q['start']==0
    local=keyaudit.clock(s['tempo'])
    start=q['start']
    assert all(clock(start+t)-clock(start)==local(t) for t,u in s['tempo'])
    assert clock(q['cut'])-clock(start)==local(s['cut'])
    edits=[]
    for x,y in zip(s['rows'],rows[a:],strict=True):
        assert (x['tick']+start,x['end']+start,x['pitch'],x['track'])==note(y)
        assert x['hand']==y['hand']
        assert all(clock(start+x[k])-clock(start)==local(x[k]) for k in ('tick','end'))
        initial=x.get('transfer')
        actual=y.get('transfer')
        if actual:
            actual=dict(actual,start=actual['start']-start,end=actual['end']-start)
            assert all(clock(start+actual[k])-clock(start)==local(actual[k]) for k in ('start','end'))
        if x['finger']!=y['finger'] or initial!=actual:
            edits.append(dict(tick=x['tick'],pitch=x['pitch'],hand=x['hand'],finger=[x['finger'],y['finger']],
                              transfer=[initial,actual]))
    assert len(edits)==q['edits']
    return dict(ms=q['pause_ms'],edits=edits,start=start,contacts=len(rows),transfers=sum('transfer'in r for r in rows),
                hash=fingerprint(q))


def timed(p,s):
    old=deepcopy((p,s))
    t=time.perf_counter_ns()
    q=contact29.solve(p,s)
    clocks['second' if p else 'first'].append(time.perf_counter_ns()-t)
    assert old==(p,s)
    assert contact29.solve(p,s)==q
    if q:
        evidence=verify(p,s,q,80)
        if q['pause_ms']:
            assert contact29.solve(p,s,q['pause_ms']-1) is None
        assert contact29.solve(p,s,q['pause_ms'])==q
    else:
        evidence=None
    assert old==(p,s)
    return q,evidence


def probe(spec,expected,measure=True):
    (a,b),base=pair(spec)
    assert all(base[k]==expected[k] for k in base)
    raw_accepted=not base['first']['failures']
    if not raw_accepted:
        assert contact29.solve(a,b) is None
    before=deepcopy((a,b))
    p,first=timed(None,a)
    assert not p or not raw_accepted or p['edits']==0
    q,second=timed(p,b) if p else (None,None)
    status=('clip rejected' if not p else 'no join' if not q else 'delay and fingers' if q['pause_ms'] and q['edits']
            else 'delay' if q['pause_ms'] else 'fingers' if q['edits'] else 'unchanged')
    assert before==(a,b)
    old_ms=expected.get('offers',{}).get('both',{}).get('ms')
    return dict(seed=spec['first']['seed'],name=spec['name'],instrument=base['instrument'],status=status,
                raw_verified=raw_accepted,original=expected['status'],prior_ms=old_ms,
                source_faults=sum(bool(v['faults']) for k in ('first','second') for v in base[k]['approaches']),
                first=first,second=second)


def aggregate(rows):
    ok=[r for r in rows if r['second']]
    fixed=[r for r in rows if not r['raw_verified']]
    return dict(asked=len(rows),prepared=sum(bool(r['first']) for r in rows),played=len(ok),
        clipped=len(fixed),clip_prepared=sum(bool(r['first']) for r in fixed),
        clip_played=sum(bool(r['second']) for r in fixed),new=sum(r['prior_ms'] is None for r in ok),
        lost=sum(r['prior_ms'] is not None and not r['second'] for r in rows),
        slower=sum(r['prior_ms'] is not None and r['second']['ms']>r['prior_ms'] for r in ok),
        faster=sum(r['prior_ms'] is not None and r['second']['ms']<r['prior_ms'] for r in ok),
        without_reported_faults=sum(not r['source_faults'] for r in ok),status=Counter(r['status'] for r in rows),
        within={n:sum(r['second']['ms']<=n for r in ok) for n in (0,20,40,60,80)},
        original_contacts=sum(r['first']['contacts'] for r in ok),
        contacts=sum(r['second']['contacts'] for r in ok),transfers=sum(r['second']['transfers'] for r in ok))


def run():
    report=dict(lock=LOCK,plan=PLAN,previous=REF,module=sha256((HERE/'contact29.py').read_bytes()).hexdigest(),
                player=PANEL['player'],controls={},rows=[])
    for name,src in h.live['scores'].items():
        args=[]
        for item in src['winners']:
            cfg=dict(item['config'])
            del cfg['tries'],cfg['silent']
            args.append(cfg)
        result=probe(dict(name=name,first=args[0],second=args[1]),old['controls'][name])
        print('Prior',name,result,flush=True)
        report['controls'][name]=result
    for vals in clocks.values():
        vals.clear()
    for spec,ref in zip(PANEL['items'],old['rows'],strict=True):
        r=probe(spec,ref)
        print(r['seed'],r['status'],len(r['first']['edits']) if r['first'] else None,
              r['second']['ms'] if r['second'] else None,flush=True)
        report['rows'].append(r)
    report['all']=aggregate(report['rows'])
    for key in ('instrument','name'):
        report[key]={value:aggregate([r for r in report['rows'] if r[key]==value]) for value in sorted({r[key] for r in report['rows']})}
    report['time_ms']={key:report_time(vals) for key,vals in clocks.items()}
    print(report['all'],report['time_ms'],flush=True)
    (HERE/'results.json').write_text(json.dumps(report,sort_keys=True,allow_nan=False,indent=1)+'\n')


if __name__=='__main__':
    run()
