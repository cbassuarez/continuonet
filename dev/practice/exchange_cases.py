"""Independent exchange experiment. No fitted data or previous listening examples.

.venv/bin/python -IB dev/practice/exchange_cases.py seal
.venv/bin/python -IB dev/practice/exchange_cases.py issue paired
.venv/bin/python -IB dev/practice/exchange_cases.py issue room --session PREFIX
Replace room with age, dry or off for the other mounted module settings.
.venv/bin/python -IB dev/practice/exchange_cases.py compare --session PREFIX
Each invocation captures one in-memory snapshot of the paired R120 practice
reader in a fresh process. JSON outputs are immutable and inputs are sealed
before the first realization. The only fitting code belongs to another task.
"""
import argparse
from collections import Counter
from contextlib import ExitStack
from copy import deepcopy
from fractions import Fraction
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
from time import monotonic
from unittest.mock import patch

for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','VECLIB_MAXIMUM_THREADS','MKL_NUM_THREADS',
            'NUMEXPR_NUM_THREADS','BLIS_NUM_THREADS'):
    os.environ[key]='1'
HERE=Path(__file__).resolve().parent
OUT=HERE.parents[1]/'local/instrument_practice/low_fifth/cases'
sys.path.insert(0,str(HERE))
from bass_cases import REFERENCE, REQUIRED, PIN, digest

RESOURCE='87fa40fc3c2efcc706b55182e6f33698279e3058cad8118235fd4f5e22c97147'
METHODS=('paired','off','age','dry','room')
SEEDS=range(73830,73860)
LEVELS=(25,50,75,100)


def exercises():
    # Each tonic occurs in all five meters, each with a different duration
    # profile. Their VI-IV approach avoids reusing the previous tonic panel.
    scales=(
        ('C',0,'C3','A2','F3','G2:7'),
        ('F',5,'F3','D3','Bb2','C3:7'),
        ('Bb',10,'Bb2','G2','Eb3','F3:7'),
        ('D',2,'D3','B2','G2','A2:7'),
        ('Gm',7,'G2','Eb3','C3','D3:#3'),
        ('Am',9,'A2','F3','D3','E3:#3'),
    )
    patterns=((1,2,1,1),(1,1,2,2),(2,1,2),(1,2,1,2,1),(2,1,1,1,1))
    meters=('4/4','3/4','2/2','6/8','3/2')
    tempi=(53,81,61,94,72)
    for seed in SEEDS:
        variation,keyNo=divmod(seed-SEEDS.start,len(scales))
        key,root,I,VI,IV,V=scales[keyNo]
        roles=dict(root=root,third=(root+(3 if key.endswith('m') else 4))%12,fifth=(root+7)%12)
        meter=meters[(variation+keyNo)%5]
        width=int(4*Fraction(meter))
        pattern=patterns[(variation+2*keyNo)%5]
        bpm=tempi[(variation+3*keyNo)%5]+keyNo
        n=len(pattern)
        for group,level in [('active',a) for a in LEVELS]+[('off',0),('sixth',100),('light',100)]:
            sixth=n//2 if group=='sixth' else None
            notes=[I+(':6' if i==sixth else '')+'*'+str(width*bars)
                   for i,bars in enumerate(pattern)]
            notes.extend(p+'*'+str(width) for p in (VI,IV,V,I))
            cfg=dict(text=' | '.join(notes),meter=meter,key=key,style='air',instrument='harpsichord',
                     timing='micro',bpm=bpm,tries=1,passes=1,seed=seed,silent=[],school='diruta',
                     closing='key',florid=level/100)
            if group=='light':
                cfg['light']=list(range(n))
            yield dict(name=f'{seed}-{group}-{level}',group=group,level=level,seed=seed,cfg=cfg,
                       roles=roles,stop=n,sixth=sixth)


def save(path, value):
    payload=json.dumps(value,allow_nan=False,separators=(',',':'))+'\n'
    if path.exists():
        assert path.read_text()==payload, f'Existing results differ in {path}'
    else:
        with path.open('x') as handle:
            handle.write(payload)


def inputs(seal=False):
    tests=list(exercises())
    assert len({r['name'] for r in tests})==len(tests)==210
    assert {r['seed'] for r in tests}==set(SEEDS)
    assert len({r['cfg']['key'] for r in tests})==6
    assert len({(r['cfg']['key'],r['cfg']['meter']) for r in tests})==30
    data=dict(sha256=digest(tests),rows=tests)
    path=OUT/'requests.json'
    if seal:
        OUT.mkdir(parents=True,exist_ok=True)
        save(path,data)
    assert json.loads(path.read_bytes())==data
    return tests


def validate(written,row):
    slots=written['slots']
    n=row['stop']
    tonic=row['roles']['root']
    vi=8 if row['cfg']['key'].endswith('m') else 9
    assert len(slots)==n+4
    assert len({s.b for s in slots[:n]})==1
    assert [s.b%12 for s in slots]==[tonic]*n+[(tonic+i)%12 for i in (vi,5,7,0)]
    assert (tonic-1)%12 in slots[-2].pcs
    pcs=set(row['roles'].values())
    for j,slot in enumerate(slots[:n]):
        if j==row['sixth']:
            assert slot.text=='6' and set(slot.pcs)!=pcs
        else:
            assert slot.text=='_' and set(slot.pcs)==pcs


def capture(api,test,method):
    import figures
    from passage_audit import capture as issued
    cfg=test['cfg']
    written=figures.read(cfg['text'],cfg['key'],float(4*Fraction(cfg['meter'])))
    validate(written,test)
    reader,realize=api['reader'],api['realize']
    chains=reader.chains
    plans,wire,events=[],{},[]
    def observe(**kwargs):
        actual=chains(**kwargs)
        plans.append(actual)
        return actual
    def invoke(payload):
        response=realize(payload)
        wire.update(json.loads(response))
        return response
    with ExitStack() as stack:
        stack.enter_context(patch.object(reader,'chains',observe))
        if method!='paired':
            exchange=api['exchange']
            stack.enter_context(patch.object(exchange,'METHOD',method))
            stack.enter_context(patch.object(exchange,'observe',lambda event:events.append(deepcopy(event))))
        try:
            result=issued(dict(api,realize=invoke),cfg)
        except ValueError as exc:
            if 'error' not in wire:
                raise
            return dict(test,error=str(exc),events=events)
    assert result['played']==test['seed'] and result['score']==written['events']
    for note,(m,on,off,tag) in zip(result['contacts'],wire['notes'],strict=True):
        assert (note['m'],note['on'],note['off'])==(m,on,off)
        note['tag']=tag
    plan=plans[-1]
    grips=[list(s['voicing']) for s in plan['structure']]
    assert len(grips)==len(written['slots'])
    return dict(test,**result,begin=result['bass'][0],end=result['bass'][test['stop']],
                length=wire['length'],grips=grips,events=events,
                fingers=plan['fingering']['assignments'],wireSHA256=digest(wire['notes']),
                tempo=[t['mpb'] for t in plan['trajectory']])


def issue(method,prefix):
    tests=inputs()
    flags=dict(REQUIRED)
    if method!='paired':
        flags['EXCHANGE']=1
    for k,v in flags.items():
        os.environ['CONTINUONET_'+k]=str(v)
    if method=='paired':
        os.environ.pop('CONTINUONET_EXCHANGE',None)
    assert os.environ.get('CONTINUONET_ANCHOR_BASS','0')=='0'
    import preview,form_test
    files,info=preview.snapshot()
    assert info['checkpoint']==PIN
    session=info['session']
    resources=digest({k:sha256(v).hexdigest() for k,v in files.items() if k!='checkpoint.json'})
    print('Snapshot',session,'resources',resources,flush=True)
    if prefix:
        assert re.fullmatch('[a-f0-9]{12,64}',prefix) and session.startswith(prefix)
    if method=='paired':
        assert resources==RESOURCE
    else:
        assert prefix
    with patch.object(preview,'snapshot',return_value=(files,info)):
        api=form_test.bridge()
    if method!='paired':
        assert api['exchange'].METHOD=='room' and callable(api['exchange'].observe)
    rows=[]
    panel=dict(session=session,checkpoint=PIN,reference=REFERENCE,flags=flags,
               resources=resources,method=method,inputs=digest(tests),rows=rows)
    start=monotonic()
    first=True
    for j,test in enumerate(tests,1):
        rows.append(capture(api,test,method))
        if first and test['group']=='active' and any(e['status']=='issued' for e in rows[-1]['events']):
            first=False
            print('First active issue',test['name'],rows[-1].get('wireSHA256'),rows[-1]['events'],flush=True)
        if j in (1,7) or j%35==0:
            print(j,method,'rows',round(monotonic()-start,2),'s',flush=True)
    name='paired' if method=='paired' else session[:12]+'-'+method
    save(OUT/(name+'.json'),panel)
    print(name,Counter(r.get('error','issued') for r in rows),flush=True)


def rowfile(method,prefix):
    name='paired' if method=='paired' else prefix[:12]+'-'+method
    path=OUT/(name+'.json')
    data=json.loads(path.read_bytes())
    assert data['method']==method and data['checkpoint']==PIN
    if method=='paired':
        assert data['resources']==RESOURCE
    else:
        assert data['session'].startswith(prefix)
    tests=inputs()
    assert digest(tests)==data['inputs']
    rows=data.pop('rows')
    for t,r in zip(tests,rows,strict=True):
        assert {k:r[k] for k in t}==t
        if 'error' not in r:
            assert r['verified']==len(r['fingers'])==len(r['contacts'])
            assert digest([[n['m'],n['on'],n['off'],n['tag']] for n in r['contacts']])==r['wireSHA256']
    return dict(data,fileSHA256=sha256(path.read_bytes()).hexdigest()),rows


def figures_repeated(r):
    # An adjacent return of the same three onset groups at the same
    # pair of internal tick intervals, inside the marked pedal only.
    groups={}
    for n in r['contacts']:
        if n['hand']=='R' and n['on']<r['end']:
            groups.setdefault(n['tick'],[]).append(n['m'])
    ordered=sorted(groups)
    def shape(i):
        ticks=ordered[i:i+3]
        return [(t-ticks[0],sorted(groups[t])) for t in ticks]
    return [ordered[i] for i in range(len(ordered)-5) if shape(i)==shape(i+3)]


def check(base,candidate,method):
    failures=[]
    def require(condition,label):
        if not condition:
            failures.append(label)
    events=candidate['events']
    for event in events:
        require(event.get('method')==method,'observerMethod')
    pools=[e for e in events if e['status']=='pool']
    issued=[e for e in events if e['status']=='issued']
    attempts=[e for e in events if e['status'] in ('issued','withdrawn','declined')]
    require(len(issued)<=1,'multipleIssues')
    require(len(attempts)<=2,'proposalLimit')
    row=dict(name=base['name'],seed=base['seed'],level=base['level'],key=base['cfg']['key'],
             group=base['group'],meter=base['cfg']['meter'],failures=failures,
             pools=pools,events=events,changed=False)
    if 'error' in base or 'error' in candidate:
        require(base.get('error')==candidate.get('error'),'availability')
        return dict(row,error=[base.get('error'),candidate.get('error')])
    row['before']=base['sha256']
    row['after']=candidate['sha256']
    row['changed']=base['wireSHA256']!=candidate['wireSHA256']
    require(row['changed']==(base['sha256']!=candidate['sha256']),'midiWireMismatch')
    require(row['changed']==bool(issued),'issueReceipt')
    for k in ('played','score','tempo','bass','length','grips','figures','begin','end'):
        require(base[k]==candidate[k],k)
    if base['group'] in ('off','light') or method=='off':
        require(not row['changed'],'protected')
    if not row['changed']:
        for k in ('contacts','fingers'):
            require(base[k]==candidate[k],'silentChange'+k)
        return row
    row.update(priorTriples=figures_repeated(base),newTriples=figures_repeated(candidate))
    for getter,label in ((lambda n:n['tick'],'onsetGroups'),(lambda n:n['m'],'perKeyAttacks')):
        require(Counter(map(getter,base['contacts']))==Counter(map(getter,candidate['contacts'])),label)
    if len(issued)!=1:
        return row
    offer=issued[0]['offer']
    slot=offer['slot']
    row['slot']=slot
    require(slot!=base['sixth'],'alteredSlot')
    row['opening']=slot<base['stop']
    if base['sixth'] is not None:
        require(abs(slot-base['sixth'])>1,'nearSixth')
    lo=round(base['score'][slot][1]*960)
    hi=round((base['score'][slot][1]+base['score'][slot][2])*960)
    early,late=offer['early'],offer['late']
    require(lo<=early[0]<late[0]<hi,'position')
    require(hi-lo>=1920,'writtenLength')
    bass=base['score'][slot][0]
    require(late[1]==bass+7 and early[1]-bass in (3,4,12,15,16),'interval')
    def index(r):
        return {(n['tick'],n['m']):n for n in r['contacts'] if n['hand']=='R'}
    old,new=index(base),index(candidate)
    prior={(early[0],early[1]),(late[0],late[1])}
    next_={(late[0],early[1]),(early[0],late[1])}
    require(old.keys()-new.keys()==prior and new.keys()-old.keys()==next_,'twoExchangedReturns')
    previous={(early[3],early[1]),(late[3],late[1])}
    for (time,m,gap,prev),change in ((early,late[0]),(late,early[0])):
        require((prev,m) in old and (prev,m) in new,'previousAttack')
        if (prev,m) in old and (prev,m) in new:
            require(old[prev,m]['end']==time-gap and new[prev,m]['end']==change-gap,'reset')
        if (time,m) in old and (change,m) in new:
            require(old[time,m]['end']==new[change,m]['end'],'finalLift')
    changed_fingers={(a['tick'],a['pitch'],a['hand']):dict(a) for a in base['fingers']}
    for (time,m,gap,prev),change in ((early,late[0]),(late,early[0])):
        changed_fingers[prev,m,'R']['end']=change-gap
        changed_fingers[change,m,'R']=dict(changed_fingers.pop((time,m,'R')),tick=change)
    require(changed_fingers=={(a['tick'],a['pitch'],a['hand']):a for a in candidate['fingers']},
            'allFingerAssignments')
    for k in ('contacts','fingers'):
        def unaffected(r):
            pitch='m' if k=='contacts' else 'pitch'
            return [n for n in r[k] if n['hand']=='L' or (n['tick'],n[pitch]) not in (prior|next_|previous)]
        require(unaffected(base)==unaffected(candidate),'outside'+k)
    # Compare every sounding key throughout the protected slot, including
    # ties across its boundaries, irrespective of the proposed exchange.
    if base['sixth'] is not None:
        _,q,d,_=base['score'][base['sixth']]
        def protected(r):
            return sorted((n['m'],max(round(960*q),n['tick']),min(round(960*(q+d)),n['end']))
                          for n in r['contacts'] if n['tick']<round(960*(q+d)) and n['end']>round(960*q))
        require(protected(base)==protected(candidate),'sixthSound')
    return row


def estimate(r,engine,env,slot=None):
    # Entire opening pedal, all hands, 25 ms bins on a common timeline.
    # The two models share the grid, but not the decay or gain scale.
    import numpy as np
    from exchange_levels import power
    begin,stop=r['begin'],r['end']
    low=r['score'][0][0]
    roles=r['roles']
    if slot is not None:
        low=r['score'][slot][0]
        begin=r['bass'][slot]
        stop=r['bass'][slot+1]
        third,={m%12 for m in r['grips'][slot]}-{low%12,(low+7)%12}
        roles=dict(root=low%12,third=third,fifth=(low+7)%12)
    edges=np.r_[np.arange(begin,stop-1e-10,.025),stop]
    t=(edges[1:]+edges[:-1])/2
    groups=np.zeros((5,len(t)))
    pcs={pc:i for i,pc in enumerate(roles.values())}
    for c in r['contacts']:
        m=c['m']
        if c['on']>=stop or c['off']+.700<=begin or m%12 not in pcs:
            continue
        age=t-c['on']
        duration=c['off']-c['on']
        if engine=='dry':
            length,curve=env[m]
            take=(age>=0)&(age<min(duration,length))
            index=np.rint((age[take]-.05)/.025).astype(int).clip(0,len(curve)-1)
            energy=curve[index]
        else:
            take=(age>=0)&(age<=duration+.700)
            energy=np.array([power(m,float(a),duration) for a in age[take]])
        groups[pcs[m%12],take]+=energy
        if m in (low,low+7):
            groups[3+(m!=low),take]+=energy
    db=10*np.log10(np.maximum(groups,1e-20))
    d,third,fifth,bass,floor5=db
    peak=db[:3].max(axis=0)
    flags=dict(low=(floor5>-55)&(floor5>bass+12),combined=(fifth>-55)&(fifth>d+12),
               clear=(peak>-55)&(db[:3].min(axis=0)>=peak-12))
    for i,name in enumerate(('rootWeak','thirdWeak','fifthWeak')):
        other=np.delete(db[:3],i,axis=0).min(axis=0)
        flags[name]=(other>-55)&(db[i]<other-12)
    return np.diff(edges),flags



def effects(base,trial):
    dt,old=base
    _,new=trial
    result={}
    def seconds(mask):
        return round(float(dt[mask].sum()),6)
    for k,a in old.items():
        b=new[k]
        good,bad=(b&~a,a&~b) if k=='clear' else (a&~b,b&~a)
        result[k]=dict(before=seconds(a),after=seconds(b),gain=seconds(good),
                       loss=seconds(bad),net=round(seconds(good)-seconds(bad),6))
    return result


def aggregate(rows):
    result={}
    for engine in ('room','dry'):
        readings=[r[engine] for r in rows]
        if not readings:
            continue
        result[engine]={}
        for key in readings[0]:
            values=[v[key] for v in readings]
            total={field:round(sum(v[field] for v in values),6) for field in values[0]}
            total['better']=sum(v['net']>0 for v in values)
            total['worse']=[r['name'] for r,v in zip(rows,values) if v['net']<0]
            result[engine][key]=total
    return result


def stats(rows):
    pools=[p for r in rows for p in r['pools']]
    return dict(requests=len(rows),pools=len(pools),offers=sum(p['count'] for p in pools),
                eligible=sum(p['eligible'] for p in pools),
                withOffers=sum(bool(p['count']) for p in pools),
                withEligible=sum(bool(p['eligible']) for p in pools),
                attempts=Counter(e['status'] for r in rows for e in r['events'] if e['status']!='pool'),
                changes=[r['name'] for r in rows if r['changed']],
                opening=[r['name'] for r in rows if r.get('opening')],
                triplesAdded=[r['name'] for r in rows if len(r.get('newTriples',()))>len(r.get('priorTriples',()))],
                failures={r['name']:r['failures'] for r in rows if r['failures']})


def compare(prefix):
    assert re.fullmatch('[a-f0-9]{12,64}',prefix)
    sys.path.insert(0,str(HERE.parents[1]/'pretrain/instrument_practice'))
    import exchange_levels
    import balance_compare
    env,bank=balance_compare.mapped()
    info,baseline=rowfile('paired',prefix)
    report=dict(baseline=info,dryBank=bank,
                tableSHA256=sha256(Path(exchange_levels.__file__).with_suffix('.json').read_bytes()).hexdigest(),
                units='seconds, positive net improves, 25 ms bin centers, 12 dB margin, -55 dBFS gate',
                scope='Full opening pedal and union of changed active slots after the pedal. Only the opening counts as the pedal. Energy sums use dry recorded keys and a predictive room table, without mixed playback.',
                methods={})
    trials={}
    targets=set()
    pins=set()
    pools={}
    for method in METHODS[1:]:
        meta,rows=rowfile(method,prefix)
        pins.add((meta['session'],meta['resources']))
        tests=[check(x,y,method) for x,y in zip(baseline,rows,strict=True)]
        trials[method]=rows
        groups={group:stats([t for t in tests if t['group']==group])
                for group in ('active','sixth','light','off')}
        for t in tests:
            if t['changed'] and t['group']=='active' and not t.get('opening'):
                targets.add((t['name'],t['slot']))
            if method!='off':
                pools.setdefault(t['name'],[]).append([p['count'] for p in t['pools']])
        report['methods'][method]=dict(info=meta,groups=groups,allRequests=stats(tests),rows=tests)
    assert len(pins)==1
    report['unequalPools']={name:p for name,p in pools.items() if p[0]!=p[1] or p[0]!=p[2]}
    for i,x in enumerate(baseline):
        if 'error' in x or x['group']!='active':
            continue
        slots=[None]+[s for name,s in sorted(targets) if name==x['name']]
        for slot in slots:
            reference={engine:estimate(x,engine,env,slot) for engine in ('room','dry')}
            for method,trial in trials.items():
                y=trial[i]
                if 'error' in y:
                    continue
                r=report['methods'][method]['rows'][i]
                scores=r if slot is None else r.setdefault('later',{}).setdefault(str(slot),{})
                for engine,base in reference.items():
                    after=estimate(y,engine,env,slot) if r['changed'] else base
                    scores[engine]=effects(base,after)
    for method,data in report['methods'].items():
        active=[r for r in data['rows'] if 'room' in r]
        later=[dict(s,name=r['name']+'-slot-'+slot) for r in active for slot,s in r.get('later',{}).items()]
        data['opening']=aggregate(active)
        data['later']=aggregate(later)
        data['levels']={str(n):aggregate([r for r in active if r['level']==n]) for n in LEVELS}
        print(method,data['groups']['active']['attempts'],data['allRequests']['failures'])
        for view in ('opening','later'):
            print(view,{k:s['net'] for k,s in data[view].get('room',{}).items()})
    print('Unequal pools',report['unequalPools'])
    save(OUT/(prefix[:12]+'-comparison.json'),report)
    assert not report['unequalPools']
    assert not any(d['allRequests']['failures'] for d in report['methods'].values())


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Keep assertions enabled')
    cli=argparse.ArgumentParser()
    cli.add_argument('action',choices=('seal','issue','compare'))
    cli.add_argument('method',nargs='?',choices=METHODS)
    cli.add_argument('--session')
    args=cli.parse_args()
    if args.action=='seal':
        print('Sealed',digest(inputs(True)))
    elif args.action=='compare':
        compare(args.session)
    elif args.method:
        issue(args.method,args.session)
    else:
        cli.error('Supply an issue method')
