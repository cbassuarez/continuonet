"""Fresh held-bass transfer exercises with short first-inversion departures.

.venv/bin/python -IB dev/practice/fade_transfer.py seal
.venv/bin/python -IB dev/practice/fade_transfer.py issue paired
.venv/bin/python -IB dev/practice/fade_transfer.py issue room --session PREFIX
Repeat with now and off. Run compare --session PREFIX to audit the new panel.
All rows are original exercises. No previous performance supplies a label.
"""
import argparse
from collections import Counter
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
OUT=HERE.parents[1]/'local/instrument_practice/resound/transfer'
sys.path.insert(0,str(HERE))
from resound_cases import (REFERENCE, REQUIRED, PIN, RESOURCE, LEVELS, save, digest,
                           capture, effects, aggregate, stats)

METHODS=('paired','off','now','room')
SEEDS=range(73940,73980)


def exercises():
    # The bass destination is the third of I, ii or IV. Its half-bar and
    # the following V are both too short for a new held-bass proposal.
    scales=(
        ('D',  2,'D3', 'F#3','G2', 'B2', 'A2:7'),
        ('F',  5,'F3', 'A2', 'Bb2','D3', 'C3:7'),
        ('Cm', 0,'C3', 'Eb3','F3', 'Ab2','G2:n3'),
        ('Em', 4,'E3', 'G2', 'A2', 'C3', 'B2:#3'),
        ('Bb',10,'Bb2','D3', 'Eb3','G2', 'F3:7'),
        ('C',  0,'C3', 'E3', 'F3', 'A2', 'G2:7'),
        ('Dm', 2,'D3', 'F3', 'G2', 'Bb2','A2:#3'),
        ('Gm', 7,'G2', 'Bb2','C3', 'Eb3','D3:#3'),
        ('Am', 9,'A2', 'C3', 'D3', 'F3', 'E3:#3'),
        ('G',  7,'G2', 'B2', 'C3', 'E3', 'D3:7'),
    )
    meters=('4/4','2/2','3/4','3/2')
    # 1.6–3.08 s nominally. The issued clock is measured independently.
    speeds=((75,69,65,61,57,53,49,45,42,39),
            (74,68,64,60,56,52,48,44,41,39),
            (112,104,96,91,85,80,74,69,63,59),
            (198,190,182,172,162,154,145,136,126,117))
    for seed in SEEDS:
        mode,k=divmod(seed-SEEDS.start,len(scales))
        key,root,I,III,IV,VI,V=scales[k]
        minor=key.endswith('m')
        third=3 if minor else 4
        roles=dict(root=root,third=(root+third)%12,fifth=(root+7)%12)
        dest=(k+mode)%3
        departure=(III,IV,VI)[dest]
        degree=(third,5,8 if minor else 9)[dest]
        meter=meters[mode]
        n=1 if (k+mode)%2 else 2
        bpm=speeds[mode][(3*k+mode*2+4)%10]
        width=int(4*Fraction(meter))
        bars=2 if meter.startswith('3/') else 1
        host=width*bars
        explicit=(k+2*mode)%4 in (0,1)
        for group,level in [('active',a) for a in LEVELS]+[('off',0),('sixth',100),('light',100)]:
            sixth=n//2 if group=='sixth' else None
            notes=[I+(':6' if i==sixth else ':53' if explicit else '')+'*'+str(host)
                   for i in range(n)]
            notes.extend((f'{departure}:6*{width/2:g} {V}*{width/2:g}',f'{I}*{width}'))
            cfg=dict(text=' | '.join(notes),meter=meter,key=key,style='air',instrument='harpsichord',
                     timing='micro',bpm=bpm,tries=1,passes=1,seed=seed,silent=[],school='diruta',
                     closing='key',florid=level/100)
            if group=='light':
                cfg['light']=list(range(n))
            yield dict(name=f'{seed}-{group}-{level}',group=group,level=level,seed=seed,cfg=cfg,
                       roles=roles,stop=n,sixth=sixth,explicit=explicit,destination=('I6','ii6','IV6')[dest],
                       bars=bars,host=host,degree=degree,shape='isolated' if n==1 else 'repeated')


def inputs(seal=False):
    tests=list(exercises())
    assert len({r['name'] for r in tests})==len(tests)==280
    assert {r['seed'] for r in tests}==set(SEEDS)
    assert len({(r['cfg']['key'],r['cfg']['meter']) for r in tests})==40
    assert set(Counter((r['shape'],r['cfg']['meter']) for r in tests).values())=={35}
    data=dict(sha256=digest(tests),rows=tests)
    path=OUT/'requests.json'
    if seal:
        OUT.mkdir(parents=True,exist_ok=True)
        save(path,data)
    assert json.loads(path.read_bytes())==data
    return tests


def issue(method,prefix):
    tests=inputs()
    flags=dict(REQUIRED)
    os.environ.pop('CONTINUONET_EXCHANGE',None)
    if method!='paired':
        flags.update(RESOUND=1,FORECAST=1)
    for k,v in flags.items():
        os.environ['CONTINUONET_'+k]=str(v)
    if method=='paired':
        os.environ.pop('CONTINUONET_RESOUND',None)
        os.environ.pop('CONTINUONET_FORECAST',None)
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
    import figures
    for t in tests:
        c=t['cfg']
        score=figures.read(c['text'],c['key'],float(4*Fraction(c['meter'])))
        assert score['slots'][t['stop']].role=='6'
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
    r={k:base[k] for k in ('name','seed','group','level','shape','destination','bars','explicit')}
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
    if base['group']!='active' or method=='off':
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
    steps=issued[0]['steps']
    require(steps[0]>=10 and min(steps)>=0,'projectedBenefit')
    return r


def pulse(base,i):
    """Independently rebuild a possible pulse from the written note and clock."""
    import forecast
    m,q,d,_=base['score'][i]
    a=round(q*960)
    stride=round(d*480)  # one internal half-bar, or 2nd downbeat in triple
    assert stride==round(960*4*Fraction(base['cfg']['meter']))//(2 if base['bars']==1 else 1)
    again=a+stride
    mpb=base['tempo'][i]
    up=again-round(.076*960000000/mpb)
    bass,=[n for n in base['contacts'] if n['tick']==a and n['track']==0]
    t0=bass['on']
    age=stride/960*mpb*1e-6
    lift=(up-a)/960*mpb*1e-6
    end=bass['off']-t0
    limit=min(5.,2*age,end)
    # Count time at the depleted level, including any partial last 25 ms window.
    key=forecast.keys()[m]
    initial=forecast.room.held(key,100)
    down=forecast.room.held(key,lift*1000)
    drop=initial-down
    import numpy as np
    edges=np.r_[np.arange(age,limit-1.e-10,.025),limit]
    spent=sum((b-a for a,b in zip(edges,edges[1:])
               if initial-forecast.room.held(key,500*(a+b))>=15),0.)
    due=bool(limit>age and 2*spent>=limit-age)
    assert due==forecast.due(m,age,limit)
    if not (1.6<=age<=5 and end-age>=.8 and down<=-37 and (drop>=15 or due)):
        return
    if not any(n['hand']=='R' and n['tick']<=up and n['end']>again for n in base['contacts']):
        return
    if m+7 not in base['grips'][i] or m+12 not in base['grips'][i]:
        return
    return dict(offer=dict(slot=i,key=m,start=a,up=up,again=again,end=bass['end']),
                age=age,lift=lift,liftLevel=down,drop=drop,limit=limit,depletedSeconds=float(spent),
                due=due,anticipatory=drop<15)


def benefit(base,candidate):
    """Independent power sum on gesture-eligible keys, without changing any contacts."""
    from math import ceil
    import forecast
    o=candidate['offer']
    i=o['slot']
    m=o['key']
    begin=base['bass'][i]
    stop=base['bass'][i+1]
    roles={k:1 if k==m+12 else 3 if k==m+7 else 2 for k in base['grips'][i]}
    roles[m]=0
    held=[(n['m'],n['on'],n['off']) for n in base['contacts']
          if n['m'] in roles and n['on']<stop and n['off']+.7>begin]
    old=next(b-a for k,a,b in held if k==m and a==begin)
    def values(power):
        root=power[0]+power[1]
        t,f=power[2:]
        above=lambda x,y:x>10**-5.5 and x>10**1.2*y
        return (above(f,power[0]),max(root,t,f)>10**-5.5 and max(root,t,f)<=10**1.2*min(root,t,f),
                above(min(t,f),root),above(min(root,f),t),above(min(root,t),f),above(f,root))
    change=[0]*6
    for j in range(ceil((begin+candidate['lift'])*40),ceil(stop*40)):
        t=j/40
        a=[0.]*4
        for k,u,v in held:
            a[roles[k]]+=forecast.power(k,t-u,v-u)
        b=list(a)
        b[0]-=forecast.power(m,t-begin,old)
        b[0]+=forecast.power(m,t-begin,candidate['lift'])
        b[0]+=forecast.power(m,t-begin-candidate['age'],old-candidate['age'])
        for k,(left,right) in enumerate(zip(values(a),values(b),strict=True)):
            change[k]+=(right-left if k==1 else left-right)
    return change


def compare(prefix):
    assert re.fullmatch('[a-f0-9]{12,64}',prefix)
    sys.path.insert(0,str(HERE.parents[1]/'pretrain/instrument_practice'))
    import forecast
    from exchange_cases import estimate
    import balance_compare
    env,bank=balance_compare.mapped()
    baseinfo,baseline=rowfile('paired',prefix)
    report=dict(baseline=baseinfo,dryBank=bank,units='seconds by 25 ms midpoint bins with partial final bin',
                scope='Forecast table estimates at 12 dB margin and -55 dBFS floor. A positive net means improved support. Rejected offers use the selection grid, signed in 25 ms units.',
                tableSHA256=sha256(Path(forecast.__file__).with_suffix('.json').read_bytes()).hexdigest(),
                methods={},candidates=[])
    snapshots=set()
    sources={}
    for method in METHODS[1:]:
        info,rows=rowfile(method,prefix)
        sources[method]=rows
        snapshots.add((info['session'],info['resources']))
        tests=[check(x,y,method) for x,y in zip(baseline,rows,strict=True)]
        groups={g:stats([t for t in tests if t['group']==g]) for g in ('active','off','light','sixth')}
        report['methods'][method]=dict(info=info,groups=groups,allRequests=stats(tests),rows=tests)
        assert not stats(tests)['failures'],stats(tests)['failures']
    assert len(snapshots)==1
    changed=[]
    for j,base in enumerate(baseline):
        r=report['methods']['room']['rows'][j]
        count=sum(p['count'] for p in r['pools'])
        # Independently reconstruct the opportunities in each non-empty pool.
        # Require exact agreement with solver counts and all attempted offers.
        choices=[]
        for i in range(base['stop'] if count else 0):
            c=pulse(base,i)
            if c is None:
                continue
            c['steps']=benefit(base,c)
            c['eligible']=c['steps'][0]>=10 and min(c['steps'])>=0
            choices.append(c)
            report['candidates'].append(dict(c,name=base['name']))
        for method in ('now','room'):
            row=report['methods'][method]['rows'][j]
            pool=[c for c in choices if method=='room' or not c['anticipatory']]
            assert len(pool)==sum(p['count'] for p in row['pools'])
            assert sum(c['eligible'] for c in pool)==sum(p['eligible'] for p in row['pools']),(base['name'],pool)
            for event in row['events']:
                if event['status']=='pool':
                    continue
                proposal,=[c for c in pool if c['offer']==event['offer']]
                assert proposal['eligible'] and proposal['steps']==event['steps']
                if event['status']=='issued':
                    row['gate']=proposal
                    changed.append((j,row['slot']))
    targets=sorted(set(changed))
    report['targets']=[dict(name=baseline[j]['name'],slot=i) for j,i in targets]
    report['differences']=[r['name'] for r,s in zip(sources['now'],sources['room'],strict=True)
                           if r.get('wireSHA256')!=s.get('wireSHA256')]
    # Reuse independent role measurements, but explicitly use the long table
    # in this analysis process. No instrument or reader is involved here.
    with patch.object(forecast.room,'power',forecast.power):
        for method,data in report['methods'].items():
            data['affected']=[]
            for j,i in targets:
                a,b=baseline[j],sources[method][j]
                def view(slot,engine='room'):
                    return effects(estimate(a,engine,env,slot),estimate(b,engine,env,slot))
                r=dict(name=a['name'],slot=i,room=view(i),dry=view(i,'dry'))
                if i+1<a['stop']:
                    r['followingTonic']=view(i+1)
                data['affected'].append(r)
            data['totals']=aggregate(data['affected'])
            print(method,data['groups']['active']['attempts'],
                  {k:v['net'] for k,v in data['totals'].get('room',{}).items()})
    print('Different now/room',report['differences'])
    save(OUT/(prefix[:12]+'-comparison.json'),report)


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
