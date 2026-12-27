"""Counterfactual mechanical bounds for each revised line with the other fingers frozen."""
from collections import Counter
from importlib.util import module_from_spec,spec_from_file_location
from pathlib import Path
import ast,csv,json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import inspect40 as own
from save import c,t,HERE,OUT,jobs,filename

PIN='6a49ea21e5464f5c35724229416985dc3d4eb944b0b336c00c3b12eda70913a9'
FUNCTIONS='d81aeb00be56f3e558fc5fe6c02c2f88b29b84f6d81b6957d58ae8a3041d03cf'
ARMS=('adjacent','principal','endpoints','free_adjacent','free')


def proposal_code():
    path=HERE.parent/'return40.py'
    raw=path.read_bytes()
    if t.sha(raw)!=PIN:
        raise ValueError('Unexpected R040 proposal module')
    text=raw.decode()
    signature='\n'.join(ast.get_source_segment(text,d) for d in ast.parse(text).body
                        if isinstance(d,ast.FunctionDef) and d.name in ('motif','proposals'))
    if t.sha(signature.encode())!=FUNCTIONS:
        raise ValueError('Unexpected R040 proposal functions')
    spec=spec_from_file_location('frozen_return40',path)
    module=module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def key(row):
    return row['tick'],row['end'],row['pitch'],row['track']


def action(n):
    return (own.tick(n['on']),own.tick(n['end']),n['m'],0 if n['bass'] else 2 if n['hand']=='R' else 1)


def fixed_midi(p,raw,g,route):
    import assess10,keyaudit
    from r029 import join29
    role,shift=route['role'],route['shift']
    selected=g.moving[role]
    host=action(selected)
    assert sum(n is selected for n in p['actions'])==1
    assert host in raw[0] and host[3]==2
    contour=route['original']
    added=[(*v,2) for v in route['notes']]
    assert len(added)==len(contour)>=3 and len(set(added))==len(added)
    assert (added[0][0],added[-1][1],added[0][2],2)==host and added[-1][2]==host[2]
    assert all(x<y for x,y,m,h in added)
    assert all(a[1]<=b[0] for a,b in zip(added,added[1:]))
    assert added[0][1]>g.check and added[1][0]>g.check and added[-1][1]<=g.z
    assert [(n[2]-host[2],n[0]-shift if j else 0,n[1]-shift if j<len(added)-1 else 0)
            for j,n in enumerate(added)]==[(m-contour[0][0],x if j else 0,y if j<len(added)-1 else 0)
                                         for j,(m,x,y) in enumerate(contour)]
    root=action(g.held)
    assert root[0]<g.t<root[1] and root[2]%12==g.s.b%12
    # Independent window test. A displaced offer cannot meet these bounds at zero shift.
    joint=max(action(n)[0] for n in g.moving.values())
    earliest=max(g.check+1,joint+round(150*960000/g.scale))
    support=min(action(n)[1] for n in (g.bass,g.held,g.moving[8-role]))
    latest=min(host[1]-round(100*960000/g.scale),support-1)
    assert earliest<=added[0][1] and added[-1][0]<=latest
    assert (shift>0)==(contour[0][2]<earliest) and (shift<0)==(contour[-1][1]>latest)
    assert not shift or (shift>0 and added[0][1]==earliest) or (shift<0 and added[-1][0]==latest)
    assert all(action(v)[0]<=g.check<added[-1][0]<action(v)[1]
               for v in (g.bass,g.held,g.moving[8-role]))
    keep=[n for n in p['actions'] if n is not selected]
    inserts=[dict(selected,on=x/960,end=y/960,m=m,kind='diminution-'+'TAS'[route['rank']]) for x,y,m,h in added]
    schedule=sorted(keep+inserts,key=lambda n:n['on'])
    variant=dict(p,actions=schedule,events=[[n['m'],n['on'],n['end']-n['on'],n['bass']] for n in schedule])
    data=assess10.encode(variant)
    new=keyaudit.decode(data)
    expected=raw[0].copy()
    expected.remove(host)
    assert new[0]==sorted(expected+added)==sorted(map(action,schedule)) and raw[1:]==new[1:]
    assert root in new[0] and all(any(x<=g.check<y and h==2 and m==pitch for x,y,m,h in new[0])
                                  for pitch in g.s.voicing)
    assert sorted((x,m,h) for x,y,m,h in new[0] if x<=g.check)==sorted((x,m,h) for x,y,m,h in raw[0] if x<=g.check)
    rows=p['fingering']['assignments']
    original,=[r for r in rows if key(r)==host]
    fixed=[r for r in rows if key(r)!=host]
    assert sorted(map(key,fixed))==expected
    witnesses=fixed+[dict(tick=x,end=y,pitch=m,track=h) for x,y,m,h in added]
    join29.complete(p,join29.sevenths(p,None),witnesses)
    scan=keyaudit.scan(*new)
    return new,scan,t.sha(data),original,fixed,added


def all_paths(raw,fixed,added):
    """Prune with necessary pair checks. Test every surviving tuple on full native verifier."""
    import substitution15 as sub
    import fingers15
    notes,tempo,ppq=raw
    # Expand only already-locked transfers into the verifier's two overlapping contacts.
    hard=[]
    for r in fixed:
        if 'transfer' in r:
            tr=r['transfer']
            hard.extend((dict(r,end=tr['end']),dict(r,tick=tr['start'],finger=tr['fingers'][1])))
        else:
            hard.append(r)
    def compatible(a,b):
        return fingers15.verify([key(a),key(b)],tempo,ppq,[a,b])
    options=[]
    for x,y,m,h in added:
        # Simultaneous contacts give necessary constraints in both verifier branches.
        sounding=[r for r in hard if r['tick']<y and x<r['end']]
        candidates=[dict(tick=x,end=y,pitch=m,track=h,hand='R',finger=f) for f in fingers15.FINGERS]
        options.append([v for v in candidates if all(compatible(v,k) for k in sounding)])
    paths=[]
    attempted=0
    def visit(used):
        nonlocal attempted
        if len(used)<len(options):
            for n in options[len(used)]:
                if all(compatible(v,n) for v in used):visit(used+[n])
            return
        attempted+=1
        rows=sorted(fixed+used,key=key)
        if sub.verify(notes,tempo,ppq,rows):
            assert sorted(map(key,rows))==notes
            assert [r for r in rows if key(r) not in added]==sorted(fixed,key=key)
            paths.append(tuple(r['finger'] for r in used))
    visit([])
    return paths,attempted,[len(o) for o in options]


def classes(paths,host,notes):
    f=host['finger']
    tr=host.get('transfer')
    last=tr['fingers'][-1] if tr else f
    def adjacent(path):
        return all(h-g==(1 if b[2]>a[2] else -1) for g,h,a,b in zip(path,path[1:],notes,notes[1:]))
    def principal(path):
        return not tr and all(n==f for n,r in zip(path,notes,strict=True) if r[2]==host['pitch'])
    def endpoints(path):
        return path[0]==f and path[-1]==last
    classes=dict(adjacent=[v for v in paths if principal(v) and adjacent(v)],
                 principal=[v for v in paths if principal(v)],
                 endpoints=[v for v in paths if endpoints(v)],
                 free_adjacent=[v for v in paths if adjacent(v)],free=paths)
    assert set(classes['adjacent'])<=set(classes['principal'])<=set(classes['endpoints'])<=set(paths)
    return classes


def one(pair,g,route,order):
    import keyaudit
    p=pair['final']
    raw=keyaudit.decode(pair['final_midi'])
    new,scan,digest,host,fixed,notes=fixed_midi(p,raw,g,route)
    result=dict(file=filename(pair['panel'],pair['index']).name,panel=pair['panel'],index=pair['index'],
                design=pair['design'],degree=pair['degree'],instrument=p['instrument'],proposal=order,
                slot=g.slot,role=route['role'],rank=route['rank'],source_rank=route['source_rank'],
                strikes=len(notes),shift=route['shift'],shift_ms=round(route['shift']*g.scale/960000,3),
                transposition=notes[0][2]-route['original'][0][0],finger=host['finger'],
                old_transfer=host.get('transfer'),fixed=len(fixed),transfers=sum('transfer' in r for r in fixed),
                midi=digest,keyboard=scan['passed'],violations=scan['violations'])
    paths,attempted,sizes=all_paths(new,fixed,notes)
    options=classes(paths,host,notes)
    if not scan['passed']:
        reason='keyboard'
    elif not paths:
        reason='simultaneous constraints' if min(sizes)==0 else 'pair constraints' if not attempted else 'full witness'
    else:
        reason='passed'
    counts={k:len(v) if scan['passed'] else 0 for k,v in options.items()}
    result.update(reason=reason,domains=sizes,attempted=attempted,witnesses=len(paths),counts=counts,
                  first={k:v[0] for k,v in options.items() if counts[k]},paths=paths)
    return result


def tally(rows):
    def count(rows):
        return dict(proposals=len(rows),positions=len({(r['file'],r['slot']) for r in rows}),
                    requests=len({r['file'] for r in rows}),designs=len({(r['panel'],r['design']) for r in rows}))
    arms={}
    for k in ARMS:
        part=[r for r in rows if r['counts'][k]]
        sizes=[r['counts'][k] for r in part]
        arms[k]=dict(**count(part),paths=sum(sizes),minimum=min(sizes,default=0),maximum=max(sizes,default=0),
                     single=sizes.count(1))
    return dict(**count(rows),arms=arms,
                reuse_required=sum(bool(r['counts']['free']) and
                    not any(all(a!=b for a,b in zip(path,path[1:])) for path in r['paths']) for r in rows),
                earlier=sum(r['shift']<0 for r in rows),later=sum(r['shift']>0 for r in rows),
                reason=Counter(r['reason'] for r in rows),
                hosts_with_transfer=sum(r['old_transfer'] is not None for r in rows),
                attempted=sum(r['attempted'] for r in rows),keyboard=sum(r['keyboard'] for r in rows))


def main():
    import reader
    ret=proposal_code()
    index=json.loads((OUT/'index.json').read_bytes())
    assert len(index['results'])==384
    rows=[]
    ref=[]
    failures=Counter()
    for record,job in zip(index['results'],jobs(),strict=True):
        if not record['selected']:continue
        pair=own.collect(record,job)
        log=[]
        candidates=ret.proposals(pair['source'],pair['final'],log)
        failures.update(r['reason'] for r in log)
        ref.append(dict(file=record['path'],count=len(candidates),log=log))
        for j,(g,route) in enumerate(candidates):
            rows.append(one(pair,g,route,j))
        assert reader.verified39(pair['final'])==pair['final_midi']
    trace=t.encoded(dict(rows=rows,offers=ref))
    (OUT/'fixed.json').write_bytes(trace)
    columns=('file','slot','role','rank','source_rank','proposal','strikes','shift','shift_ms','transposition',
             'finger','old_transfer','fixed','transfers','keyboard','reason',*ARMS,'adjacent_example','free_example')
    def example(r,k):return '-'.join(map(str,r['first'].get(k,())))
    with (HERE/'fixed.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=columns,lineterminator='\n',extrasaction='ignore')
        w.writeheader()
        for r in rows:
            w.writerow(dict(r,**r['counts'],old_transfer=int(bool(r['old_transfer'])),
                            adjacent_example=example(r,'adjacent'),free_example=example(r,'free')))
    result=dict(original_source=PIN,proposal_functions=FUNCTIONS,trace=t.sha(trace),method=t.sha(Path(__file__).read_bytes()),
        table=t.sha((HERE/'fixed.csv').read_bytes()),refs=len(index['results']),selected=len(ref),
        screen=failures,all=tally(rows),exact=tally([r for r in rows if not r['shift']]),
        shifted=tally([r for r in rows if r['shift']]),roles={str(j):tally([r for r in rows if r['role']==j]) for j in (3,5)})
    for k in ('all','exact','shifted'):print(k,result[k],flush=True)
    (HERE/'fixed.json').write_text(json.dumps(result,indent=1)+'\n')


if __name__=='__main__':
    c.enter()
    main()
