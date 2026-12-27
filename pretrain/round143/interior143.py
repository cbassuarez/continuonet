"""Keep a written 7/6/3 across a long internal fifth without forgetting the close."""
from math import isclose

def target(base,fixed):
    if (not base['key'].endswith('m')or base.get('bass_inferred')or base['instrument']!='harpsichord'
        or base['round022'].keys() & {'ground28','return40','hand28'}
        or base['round022']['details'].get('approaches')):return
    slots=base['structure']
    from r022.cadence import policy
    for cadence in base['cadential']['cadences']:
        i,j=cadence['approach'],cadence['arrival']
        if (cadence['kind']!='half' or cadence['level']!='internal'or j!=i+1
            or i in fixed or j in fixed or j+1>=len(slots)):continue
        a,b,c=slots[i:j+2]
        if (a['part']or b['part']or b['beat']!=0 or b['d']<base['meter']or
            a['event']+1!=b['event']or b['event']+1!=c['event']or b['cycle']!=c['cycle']
            or b['local']<=0 or c['local']<=0 or not all(s.get('bass')for s in (a,b,c))
            or not isclose(a['t']+a['d'],b['t'],abs_tol=1e-7)
            or not isclose(b['t']+b['d'],c['t'],abs_tol=1e-7)
            or set(a['degrees'])!={7,6,3}or set(b['degrees'])!={8,5,3}
            or len(a['must'])!=3 or len(b['must'])!=3 or b['degrees'][8]!=b['b']%12
            or b['degrees'][5]!=(b['b']+7)%12):continue
        row=policy.target(base['key'],a,b,True)
        if row and row['family']=='retained-seventh':
            yield i,dict(row,slot=i,clause='inner-fifth')

def recall(base,e,i,m):
    # The original sampled continuation still carries the register of the
    # next cadence. Prefer it only among positive-mass, reachable pairs.
    e.retained143=(i+1,m)
    pairs=dict(getattr(e,'pairs140',{}))
    for j in range(i+2,len(e.path)-1):
        v=base['voicelines'][j]
        if v.get('previous_grip') and v.get('continuation'):
            pairs.setdefault(j,(base['structure'][j]['voicing'],v['continuation']))
    e.pairs140=pairs

def common(p,i):
    e=p.env
    j,m=getattr(e,'retained143',(None,None))
    if i!=j or e.carry[i]!={m}or m not in e.leave[i-1]:return False
    s=e.sl[i]
    return (getattr(s,'arrival',None)=='half'and m in e.path[i-1]and m in e.path[i]
            and m%12==s.b%12 and any(n['hand']=='R'and n['m']==m and
                n['a']<round(s.t*960)<n['u'] for n in p.kb.notes))

def plan(base,packet,respond,fixed):
    from r043 import rehearse43
    if not rehearse43.fresh():return base
    options=list(target(base,fixed))
    if len(options)!=1:return base
    i,row=options[0]
    from r022.cadence import policy
    from r028 import ground28
    from r029 import join29
    from r046 import lead46
    import legacy06
    marks={row['event']:row['degree']}
    start=round(960*base['structure'][i]['t'])
    expected={i:row}
    original=base['round022']
    past=next(r for r in policy.inspect(base,marks)if r['slot']==i)
    if not past['faults']:return base
    details=dict(slot=i,degree=row['degree'],issues=past['faults'],selected=False)
    cfg=packet['config']
    job=dict(packet,config=dict(cfg,round022=dict(cfg['round022'],landings=marks)))
    try:
        with ground28.schedule(base,expected,recall):
            trial=ground28.handle(job,respond)
        ground28.prove(base,trial,start,cfg['rh_options']['omit'])
        lead46.check(base,trial)
        trace=trial['round022']
        arrivals={r['slot']:r for r in trace['details']['approaches']}
        if i not in arrivals:raise ValueError('Missing internal fifth')
        arrivals[i]['clause']=row['clause']
        join29.complete(trial,arrivals,trial['fingering']['assignments'])
        if base['voicelines'][i+1].get('speaking')and not trial['voicelines'][i+1].get('speaking'):
            raise ValueError('Lost support on the fifth')
    except (ValueError,AssertionError,legacy06.Rejected) as exc:
        original['interior143']=dict(details,reason=str(exc)[:100])
        return base
    trace['changed']=True
    if 'coverage24' in original:trace['coverage24']=original['coverage24']
    trace['interior143']=dict(details,selected=True,source=original['sha256'])
    return trial
