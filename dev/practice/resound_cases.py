"""Native held-bass controls. Use fresh interpreters and one CPU.

.venv/bin/python -IB dev/practice/resound_cases.py seal
.venv/bin/python -IB dev/practice/resound_cases.py issue paired
.venv/bin/python -IB dev/practice/resound_cases.py issue room --session PREFIX
Repeat with fade, off, then compare --session PREFIX. Opening roles use
the same isolated-key table and dry-bank observations as the exchange study.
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


HERE=Path(__file__).resolve().parent
OUT=HERE.parents[1]/'local/instrument_practice/resound/cases'
sys.path.insert(0,str(HERE))
from exchange_cases import (REFERENCE, REQUIRED, PIN, RESOURCE, LEVELS, save, digest,
                            estimate, effects, aggregate)

METHODS=('paired','off','fade','room')
SEEDS=range(73900,73940)


def exercises():
    # Each pairing changes only the number of written tonic slots and seed.
    # The short departure cannot admit a new full-bar bass renewal.
    # Minor dominants spell raised leading tones relative to the signature.
    keys={
        'C': (0,'C3','F3','A2','G2:7'),
        'G': (7,'G2','C3','E3','D3:7'),
        'F': (5,'F3','Bb2','D3','C3:7'),
        'D': (2,'D3','G2','B2','A2:7'),
        'Bb':(10,'Bb2','Eb3','G2','F3:7'),
        'Gm':(7,'G2','C3','Eb3','D3:#3'),
        'Dm':(2,'D3','G2','Bb2','A2:#3'),
        'Em':(4,'E3','A2','C3','B2:#3'),
        'Am':(9,'A2','D3','F3','E3:#3'),
        'Cm':(0,'C3','F3','Ab2','G2:n3'),
    }
    profiles=(
        ('C','4/4',1,48), ('Dm','2/2',1,54), ('D','3/4',1,57), ('Gm','3/4',2,67),
        ('F','3/2',1,71), ('Am','6/8',2,78), ('Bb','4/4',1,66), ('Em','2/2',1,60),
        ('Cm','3/4',1,74), ('G','3/4',2,50), ('Dm','3/2',1,89), ('C','6/8',1,61),
        ('Gm','4/4',1,55), ('F','2/2',1,86), ('Am','3/4',2,82), ('D','6/8',2,64),
        ('G','4/4',1,75), ('Bb','3/2',1,62), ('Em','4/4',1,52), ('Cm','2/2',1,46),
    )
    for seed in SEEDS:
        profile,single=divmod(seed-SEEDS.start,2)
        key,meter,bars,bpm=profiles[profile]
        n=1 if single else 3
        root,I,IV,VI,V=keys[key]
        minor=key.endswith('m')
        roles=dict(root=root,third=(root+(3 if minor else 4))%12,fifth=(root+7)%12)
        width=int(4*Fraction(meter))
        host=width*bars
        explicit=profile%4 in (1,2)
        departure=VI if profile%4 in (0,1) else IV
        degree=(8 if minor else 9) if departure==VI else 5
        for group,level in [('active',a) for a in LEVELS]+[('off',0),('sixth',100),('light',100)]:
            sixth=n//2 if group=='sixth' else None
            notes=[I+(':6' if i==sixth else ':53' if explicit else '')+'*'+str(host)
                   for i in range(n)]
            notes.extend((f'{departure}*{width/2:g} {V}*{width/2:g}',f'{I}*{width}'))
            cfg=dict(text=' | '.join(notes),meter=meter,key=key,style='air',instrument='harpsichord',
                     timing='micro',bpm=bpm,tries=1,passes=1,seed=seed,silent=[],school='diruta',
                     closing='key',florid=level/100)
            if group=='light':
                cfg['light']=list(range(n))
            yield dict(name=f'{seed}-{group}-{level}',group=group,level=level,seed=seed,cfg=cfg,
                       roles=roles,stop=n,sixth=sixth,profile=profile,explicit=explicit,
                       bars=bars,host=host,degree=degree,shape='isolated' if single else 'repeated')


def inputs(seal=False):
    tests=list(exercises())
    assert len({r['name'] for r in tests})==len(tests)==280
    assert {r['seed'] for r in tests}==set(SEEDS)
    assert len({r['cfg']['key'] for r in tests})==10
    assert len({(r['shape'],r['profile']) for r in tests})==40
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
    assert len(slots)==n+3
    assert len({s.b for s in slots[:n]})==1
    assert [s.b%12 for s in slots]==[tonic]*n+[(tonic+i)%12 for i in (row['degree'],7,0)]
    assert (tonic-1)%12 in slots[-2].pcs
    pcs=set(row['roles'].values())
    for j,slot in enumerate(slots[:n]):
        assert slot.d==row['host']
        if j==row['sixth']:
            assert slot.text=='6' and set(slot.pcs)!=pcs
        else:
            assert slot.text==('53' if row['explicit'] else '_') and set(slot.pcs)==pcs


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
            resound=api['resound']
            stack.enter_context(patch.object(resound,'METHOD',method))
            stack.enter_context(patch.object(resound,'observe',lambda event:events.append(deepcopy(event))))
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
    os.environ.pop('CONTINUONET_EXCHANGE',None)
    if method!='paired':
        flags['RESOUND']=1
    for k,v in flags.items():
        os.environ['CONTINUONET_'+k]=str(v)
    if method=='paired':
        os.environ.pop('CONTINUONET_RESOUND',None)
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
        assert api['resound'].METHOD=='room' and callable(api['resound'].observe)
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
        if j in (1,7) or j%70==0:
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


def check(base,trial,method):
    failures=[]
    def require(ok,label):
        if not ok:
            failures.append(label)
    events=trial['events']
    pools=[e for e in events if e['status']=='pool']
    attempts=[e for e in events if e['status'] in ('issued','withdrawn','declined')]
    issued=[e for e in attempts if e['status']=='issued']
    require(all(e.get('method',method)==method for e in events),'observerMethod')
    require(len(pools)<=1 and len(attempts)<=2 and len(issued)<=1,'attempts')
    r={k:base[k] for k in ('name','seed','group','level','shape','profile','bars','explicit')}
    meter=base['cfg']['meter']
    r.update(meter=meter,key=base['cfg']['key'],pools=pools,events=events,
             failures=failures,changed=False)
    if 'error' in base or 'error' in trial:
        require(base.get('error')==trial.get('error'),'availability')
        return dict(r,error=[base.get('error'),trial.get('error')])
    changed=base['wireSHA256']!=trial['wireSHA256']
    r.update(before=base['sha256'],after=trial['sha256'],changed=changed)
    require(changed==(base['sha256']!=trial['sha256']),'midiWire')
    require(changed==bool(issued),'issueReceipt')
    for k in ('played','score','tempo','bass','length','grips','begin','end','figures'):
        require(base[k]==trial[k],k)
    if (base['group']!='active' or method=='off' or meter=='6/8'
            or meter.startswith('3/') and base['bars']==1):
        require(not changed,'protected')
    if not changed:
        for k in ('contacts','fingers'):
            require(base[k]==trial[k],'silentChange'+k)
        return r
    require(trial['verified']==base['verified']+1,'singleAddition')
    for k in ('contacts','fingers'):
        right=lambda q:[v for v in q[k] if v['hand']=='R']
        require(right(base)==right(trial),'right'+k)
    if len(issued)!=1:
        return r
    offer=issued[0]['offer']
    i,m,start,up,again,end=(offer[k] for k in ('slot','key','start','up','again','end'))
    r['slot']=i
    require(0<=i<base['stop'],'outsideOpening')
    if not 0<=i<base['stop']:
        return r
    pitch,q,d,_=base['score'][i]
    ticks=round(960*4*Fraction(meter))
    require(i!=base['sixth'] and pitch==m,'host')
    require(round(960*q)==start<up<again<end<=round(960*(q+d)),'span')
    require(again%ticks==0 or (meter in ('4/4','2/2') and again%ticks==ticks//2),'pulse')
    require(d*960>=ticks,'bar')
    # All original annotations and contacts survive, except the earlier
    # release of track 0. The single duplicate uses its original left finger.
    seconds=lambda tick:base['bass'][i]+(tick-start)/960*base['tempo'][i]*1e-6
    def keyed(row,k,attr):
        return {(n['tick'],n[attr]):n for n in row[k] if n['hand']=='L'}
    before=keyed(base,'contacts','m')
    after=keyed(trial,'contacts','m')
    require(after.keys()-before.keys()=={(again,m)} and not before.keys()-after.keys(),'leftKeys')
    if (start,m) not in before or (again,m) not in after:
        failures.append('missingContact')
        return r
    bass=before[start,m]
    extra=after[again,m]
    require(bass['track']==0 and bass['kind']=='bass' and bass['end']==end,'written')
    require(extra['track']==1 and extra['kind']=='repeat' and extra['end']==end,'duplicate')
    require(extra['on']==seconds(again) and extra['off']==bass['off'],'finalRelease')
    before[start,m]=dict(bass,end=up,off=seconds(up))
    before[again,m]=extra
    require(before==after,'leftContacts')
    fingers=keyed(base,'fingers','pitch')
    original=fingers[start,m]
    fingers[start,m]=dict(original,end=up)
    fingers[again,m]=dict(original,tick=again,track=1)
    require(fingers==keyed(trial,'fingers','pitch'),'leftFingers')
    require(any(n['hand']=='R' and n['tick']<=up and n['end']>again
                for n in trial['contacts']),'rightSupport')
    require(sum(n['hand']=='L' and n['tick']<end and n['end']>start
                for n in base['contacts'])==1,'leftDensity')
    age=extra['on']-bass['on']
    remaining=extra['off']-extra['on']
    r.update(age=age,remaining=remaining,reset=extra['on']-seconds(up))
    require(1.6<=age<=5 and remaining>=.8,'elapsed')
    require(abs(r['reset']-.076)<=base['tempo'][i]*.5/960e6+1e-10,'liftInterval')
    import exchange_levels
    key=exchange_levels.calibration()['keys'][str(m)]
    # The calibrated attack window is centred 100 ms into the stroke.
    down=exchange_levels.held(key,(seconds(up)-bass['on'])*1000)
    drop=exchange_levels.held(key,100)-down
    r.update(liftLevel=down,drop=drop)
    require(down<=-37 and drop>=15,'decay')
    if method=='room':
        steps=issued[0]['steps']
        require(steps[0]>=10 and min(steps)>=0,'projectedBenefit')
    return r


def stats(rows):
    pools=[p for r in rows for p in r['pools']]
    return dict(requests=len(rows),pools=len(pools),offers=sum(p['count'] for p in pools),
                eligible=sum(p['eligible'] for p in pools),
                withOffers=sum(bool(p['count']) for p in pools),
                withEligible=sum(bool(p['eligible']) for p in pools),
                attempts=Counter(e['status'] for r in rows for e in r['events'] if e['status']!='pool'),
                changes=[r['name'] for r in rows if r['changed']],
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
                scope='Full opening pedal or isolated tonic. Estimates from isolated dry attacks and fitted room table without mixed playback.',
                methods={})
    trials={}
    pins=set()
    pools={}
    for method in METHODS[1:]:
        meta,rows=rowfile(method,prefix)
        pins.add((meta['session'],meta['resources']))
        tests=[check(x,y,method) for x,y in zip(baseline,rows,strict=True)]
        trials[method]=rows
        groups={g:stats([t for t in tests if t['group']==g]) for g in ('active','sixth','light','off')}
        if method!='off':
            for t in tests:
                pools.setdefault(t['name'],[]).append([p['count'] for p in t['pools']])
        report['methods'][method]=dict(info=meta,groups=groups,allRequests=stats(tests),rows=tests)
    assert len(pins)==1
    report['unequalPools']={n:p for n,p in pools.items() if p[0]!=p[1]}
    for i,x in enumerate(baseline):
        if 'error' in x or x['group']!='active':
            continue
        for engine in ('room','dry'):
            ref=estimate(x,engine,env)
            for method,trial in trials.items():
                y=trial[i]
                if 'error' not in y:
                    row=report['methods'][method]['rows'][i]
                    row[engine]=effects(ref,estimate(y,engine,env) if row['changed'] else ref)
    for method,data in report['methods'].items():
        active=[r for r in data['rows'] if 'room' in r]
        data['opening']=aggregate(active)
        for key in ('level','shape','meter'):
            data[key]={}
            for v in sorted({r[key] for r in active}):
                part=[r for r in active if r[key]==v]
                data[key][str(v)]=dict(counts=stats(part),metrics=aggregate(part))
        print(method,data['groups']['active']['attempts'],data['allRequests']['failures'])
        print('opening',{k:s['net'] for k,s in data['opening']['room'].items()})
    print('Unequal pools',report['unequalPools'])
    assert not report['unequalPools']
    assert not any(d['allRequests']['failures'] for d in report['methods'].values())
    save(OUT/(prefix[:12]+'-comparison.json'),report)


def diagnose(prefix):
    """Observe the original fade ordering and veto without replacing its decisions."""
    os.environ.pop('CONTINUONET_EXCHANGE',None)
    for k,v in dict(REQUIRED,RESOUND=1).items():
        os.environ['CONTINUONET_'+k]=str(v)
    import preview,form_test
    files,info=preview.snapshot()
    print('Snapshot',info['session'],flush=True)
    assert info['session'].startswith(prefix)
    with patch.object(preview,'snapshot',return_value=(files,info)):
        api=form_test.bridge()
    x=api['resound']
    old=rowfile('fade',prefix)[1]
    base=rowfile('paired','')[1]
    trace=[]
    frames={}
    # sys.setprofile records only arguments and returns from three diagnostics.
    # No reader, physical or scoring decisions are replaced.
    def profile(frame,event,outcome):
        if event!='return' or frame.f_code not in observed:
            return
        local=frame.f_locals
        if frame.f_code is x.split.__code__:
            if local['i']!=local['o']['slot']:
                return
            p=local['p']
            i=local['i']
            trace.append(dict(status='split',offer=local['o'],inserted=outcome!=local['events'],
                old=local['events'],new=outcome,
                guard=dict(organ=bool(p.env.organ),enter=bool(p.env.enter[i]),
                    leave=bool(p.env.leave[i]),carry=bool(p.env.carry[i]),forced=i in p.forced,
                    meter=i in p.meter_mask,hide=i in p.hide_rhythm,prior=bool(p.log[-1].get('prior')),
                    simplified=bool(p.log[-1].get('simplified')),cadStart=i in p.kb.cad.starts,
                    cadLand=i in p.kb.cad.land,multi=bool(p.env.score[p.env.sl[i].event]['multi']))))
        elif frame.f_code is x.preserves.__code__:
            a,b=local['base'],local['trial']
            expected=local['expected']
            actual=x.exchange.index(b)
            delta=[(expected.get(k),actual.get(k)) for k in sorted(set(expected)|set(actual))
                   if expected.get(k)!=actual.get(k)]
            diff=[k for k in ('seed','instrument','expanded','key','time_signature','bpm',
                  'bass','structure','registration','length') if a[k]!=b[k]]
            choices=lambda p:[(e['mpb'],e['action'],e['mode']) for e in p['trajectory']]
            trace.append(dict(status='preserves',offer=local['o'],approved=outcome,
                              fields=diff,choices=choices(a)==choices(b),assignmentDelta=delta))
        elif frame.f_code is x.order.__code__:
            frames['plan']=local['base']
    observed={x.order.__code__,x.split.__code__,x.preserves.__code__}
    tests=[]
    for i,t in enumerate(inputs()):
        if t['group']!='active':
            continue
        trace.clear()
        frames.clear()
        try:
            sys.setprofile(profile)
            fresh=capture(api,t,'fade')
        finally:
            sys.setprofile(None)
        assert json.loads(json.dumps(fresh))==old[i],t['name']
        tests.append(dict(name=t['name'],trace=deepcopy(trace),
                          gates=gate_audit(x,frames['plan'],base[i],fresh)))
        if t['seed']==73939 and t['level']==100:
            print('Veto',[t for t in trace if t['status']=='preserves'],flush=True)
        if len(tests)%40==0:
            print(len(tests),'verified',flush=True)
    save(OUT/(prefix[:12]+'-gates.json'),dict(session=info['session'],rows=tests))


def gate_audit(x,plan,row,fresh):
    """Enumerate opening slots with current meter and structural guards.

    Future levels stop before the next pulse or key-up at 5 s maximum.
    These are upper bounds only. No candidate is played outside the policy.
    """
    sig=tuple(plan['time_signature'])
    if sig==(6,8):
        assert not fresh['events'][0]['count']
        return [dict(slot=i,status='compound') for i in range(row['stop'])]
    assert sig in ((4,4),(2,2),(3,4),(3,2))
    bar=3840*sig[0]//sig[1]
    stride=bar//2 if sig[0] in (2,4) else bar
    sl=plan['structure']
    rows=x.exchange.index(plan)
    clock=x.record.clock(plan)[1]
    at=lambda t:clock(t/960)
    keys=x.exchange_levels.calibration()['keys']
    checks=[]
    eligible=0
    for v in plan['voicelines']:
        i=v['slot']
        if i>=row['stop']:
            continue
        out=dict(slot=i)
        checks.append(out)
        s=sl[i]
        m=s['b']
        a=round(s['t']*960)
        b=a+round(s['d']*960)
        if b-a<=stride:
            out['status']='noPulse'
            continue
        if v.get('prior') or v.get('simplified') or v['action']!='base' or not x.stable(sl,i):
            out['status']='gesture'
            continue
        grip=set(s['voicing'])
        if (b-a<bar or round(s['beat']*960)%bar or len(grip)!=3 or m+7 not in grip
                or m+12 not in grip or s['degrees'][5]!=(m+7)%12
                or {k%12 for k in grip}!=set(s['pcs']) or any(str(k) not in keys for k in grip|{m})):
            out['status']='grip'
            continue
        active=[f for f in rows.values() if f['tick']<b and f['end']>a]
        left=[f for f in active if f['hand']=='L']
        if (len(left)!=1 or left[0]['track']!=0 or left[0]['tick']!=a or left[0]['pitch']!=m
                or 'transfer' in left[0] or left[0]['end']>b
                or any(f['pitch'] not in grip for f in active if f['hand']=='R')):
            out['status']='hands'
            continue
        end=left[0]['end']
        tick=a+stride
        if end<=tick:
            out['status']='releasedBeforePulse'
            continue
        assert end<=tick+stride
        up=tick-round(.076*960000000/plan['trajectory'][s['event']]['mpb'])
        age=at(tick)-at(a)
        remaining=at(end)-at(tick)
        lift=at(up)-at(a)
        supported=any(f['hand']=='R' and f['tick']<=up and f['end']>tick for f in active)
        key=keys[str(m)]
        level=lambda t:x.exchange_levels.held(key,1000*t)
        down=level(lift)
        drop=level(.1)-down
        until=min(5.,at(end)-at(a),at(tick+stride)-at(a))
        best=max([drop]+[level(.1)-level(j/40) for j in range(int(lift*40)+1,int(until*40)+1)])
        time=1.6<=age<=5 and remaining>=.8
        absolute=down<=-37
        passed=time and absolute and supported and drop>=15
        eligible+=int(passed)
        offer=dict(slot=i,key=m,start=a,up=up,again=tick,end=end)
        steps=x.benefits(plan,rows,at,offer)
        exposure=steps[0]>=10 and min(steps)>=0
        out.update(status='offered' if passed else 'gated',m=m,age=age,remaining=remaining,
                   supported=supported,time=time,absolute=absolute,lift=lift,down=down,drop=drop,
                   until=until,peakDrop=best,steps=steps,exposure=exposure,
                   prospect=time and absolute and supported and drop<15<=best)
    assert len(checks)==row['stop']
    assert eligible==fresh['events'][0]['count'],(row['name'],checks,fresh['events'])
    return checks


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Keep assertions enabled')
    cli=argparse.ArgumentParser()
    cli.add_argument('action',choices=('seal','issue','compare','diagnose'))
    cli.add_argument('method',nargs='?',choices=METHODS)
    cli.add_argument('--session')
    args=cli.parse_args()
    if args.action=='seal':
        print('Sealed',digest(inputs(True)))
    elif args.action=='diagnose':
        diagnose(args.session)
    elif args.action=='compare':
        compare(args.session)
    elif args.method:
        issue(args.method,args.session)
    else:
        cli.error('Supply an issue method')
