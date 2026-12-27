"""Paired test on the actual verified contacts from read48, isolated from the player."""
from collections import Counter
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from read48 import ARCHIVES, FROZEN, DATA, HERE, jobs, encode, sha
import json,csv
import report46, audit


def evidence(p,j,d):
    assert p['status'] in ('ordinary','declined','explicit','off')
    assert sorted(map(int,p['by_join']))==d['approaches']
    assert sorted((r['tick'],r['pitch']) for r in p['rows'] if r['track']==0)==[(a,m) for a,b,m in d['bounds']]
    assert d['bounds']==[[round(x['t']*960),round((x['t']+x['d'])*960),x['b']] for x in p['structure']]
    assert all(0<=r['tick']<r['end']<=d['bounds'][-1][1] for r in p['rows'])
    marks=report46.prior_and_marks(p,d)
    joins=[audit.join(j,d,p,i) for i in d['approaches']]
    h=p['physical']
    return dict(played=int(p['status']=='explicit'),physical=int(not h['missing'] and not h['unresolved_exact']),
                judge=int(p['judge']=='accepted'),right=sum(r['track']==2 for r in p['rows']),
                complete=sum(x['ok'] for x in joins),held=sum(bool(x['held']) for x in joins),
                support80=sum(x['ms80'] for x in joins),opportunities=len(joins),marks=len(marks['marks']),
                binds=len(marks['binds']),outgoing=len(marks['outgoing']),unkept=len(marks['unkept']),
                losses=len(marks['misses']),transfers=h['transfers']),marks,joins


def gesture(p,d):
    """Recover the shape from the decoded keys, independent of the stroke's observer."""
    log=p['log']
    c=log['change']
    i=c['event']
    lo,hi,bass=d['bounds'][i]
    assert i==c['slot'] and lo==c['cut'] and (log['requested'] is None or log['requested']==i)
    old=sorted(n['m'] for n in c['before'])
    ms=lambda x,y:audit.length(p['tempo'],x,y)
    fresh=sorted((r for r in p['rows'] if r['track'] and lo<=r['tick']<hi),key=audit.contact)
    kept=[r for r in p['rows'] if r['track'] and r['tick']<lo<r['end']]
    t=[r['tick'] for r in fresh]
    z=[r['end'] for r in fresh]
    x=[r['pitch'] for r in fresh]
    mode=log['mode']
    measure=dict(pitches=x,onset_ms=[round(ms(lo,k),1) for k in t],kept=[r['pitch'] for r in kept],
                 hands=''.join(r['hand'] for r in fresh),future=c['future_refingered'])
    measure['releases']=all(max((r['end'] for r in fresh if r['pitch']==n['m']),default=-1)==round(n['end']*960)
                            for n in c['before'])
    good=(all(ms(u,v)>=30 for u,v in zip(t,t[1:])) and all(ms(u,v)>=60 for u,v in zip(t,z))
          and len(kept)==int(mode.startswith('held_')) and sorted(set(x)&set(old))==old
          and [k for k,r in enumerate(fresh) if r['track']==1]==([0] if mode=='redistribute' else []))
    if mode.startswith('held_'):
        shape=(x==(old if mode=='held_up' else old[::-1]) and ms(t[0],t[1])>=150
               and len(kept)==1 and ms(t[1],kept[0]['end'])>=80)
    elif mode=='alternate':
        gaps=[ms(max(z[k:k+3]),t[k+3]) for k in (0,3)]
        measure['lifts_ms']=[round(g,2) for g in gaps]
        shape=x==old+old[::-1]+old and min(gaps)>=70 and all(min(z[k:k+3])>t[k+2] for k in (0,3,6))
    elif mode=='redistribute':
        shape=x==old and 7<=x[0]-bass<=12 and ms(t[0],t[1])>=95
    else:
        j,=(k for k,key in enumerate(x) if key not in old)
        distance=ms(t[j+1],z[j])
        measure['overlap_ms']=round(distance,2)
        if mode=='crush':shape=len(x)==4 and abs(x[j+1]-x[j])==1 and 30<=distance<=54
        else:
            shape=(mode=='passing' and len(x)==5 and 1<=x[j+1]-x[j]<=2 and 1<=x[j]-x[j-1]<=2
                   and z[j-1]<t[j] and distance<0 and x[j-1]==x[j+2])
    measure['played']=bool(shape and good and measure['releases'])
    return measure


def pair(idx,j,d,base,trial,stroke):
    arm='off' if stroke['mode']=='off' else ('protected' if 'event' in stroke else 'active')
    row=dict(index=idx,arm=arm,request=stroke,instrument=j['cfg']['instrument'],degree=j['degree'],status=trial['status'],
             isolated=False,ordinary=base['status'],midi=trial.get('midi'),plain=base.get('midi'))
    if 'rows' not in trial or 'rows' not in base:
        return dict(row,error=trial.get('reason',base.get('reason')))
    a,old,u=evidence(base,j,d)
    b,new,v=evidence(trial,j,d)
    log=trial['log']
    played=trial['status']=='explicit'
    slot=log['change']['event'] if played else None
    lo,hi,m=d['bounds'][slot] if played else (-1,-1,None)
    witness=gesture(trial,d) if played else {}
    protected=set(r for k in d['approaches'] for r in (k,k+1))
    protected.update(r for z in base['cadences'] for r in (z['approach'],z['arrival']))
    protected.add(d['positions']-1)
    def assigned(p,condition):return Counter(encode(r) for r in p['rows'] if condition(r))
    def outside(r):return r['track']==0 or not lo<=r['tick']<hi
    def far(p):return Counter(audit.contact(r) for r in p['rows'] if outside(r))
    def actions(p):return Counter(encode(x) for x in p['actual'] if x[0]!=slot or x[4]=='L' and x[5]=='bass')
    def lines(p):return [x for i,x in enumerate(p['lines_sha']) if i!=slot]
    def outside_assignments(f):return assigned(base,f)!=assigned(trial,f)
    dropped=far(base)-far(trial)
    added=far(trial)-far(base)
    def inside(p):return [r for r in p['rows'] if not outside(r)]
    def final_key(p,key):
        return max((r['end'] for r in inside(p) if r['pitch']==key),default=-1)
    same_releases=all(final_key(base,r['pitch'])==final_key(trial,r['pitch']) for r in inside(base))
    before={(r['tick'],r['end'],r['pitch'],r['track']):r for r in base['rows'] if outside(r)}
    after={(r['tick'],r['end'],r['pitch'],r['track']):r for r in trial['rows'] if outside(r)}
    refinger=sum(before[k]!=after[k] for k in before.keys()&after.keys())
    lost={key:len(set(old[key])-set(new[key])) for key in ('marks','outgoing','binds')}
    lost.update({k:sum(bool(x[k]) and not y[k] for x,y in zip(u,v,strict=True)) for k in ('ok','held','ms80')})
    metadata=[k for k in base['meta'] if k!='voicelines' and base['meta'][k]!=trial['meta'][k]]
    reserved=set(r for k in d['approaches'] for r in (k,k+1))
    def crossed(r):return any(r['tick']<d['bounds'][i][1] and d['bounds'][i][0]<r['end'] for i in reserved)
    def bass_notes(q):return sorted(audit.contact(r) for r in q['rows'] if r['track']==0)
    changes=dict(contacts=bool(dropped or added),rows=outside_assignments(outside),
        other_fingers=bool(refinger),bass=outside_assignments(lambda r:r['track']==0),
        bass_notes=bass_notes(base)!=bass_notes(trial),
        bass_fingers=any(before[k]!=after[k] for k in before.keys()&after.keys() if k[3]==0),
        reserved_sound=outside_assignments(crossed),held_row=any(x['held']!=y['held'] for x,y in zip(u,v,strict=True)),
        other_left=outside_assignments(lambda r:r['hand']=='L' and outside(r)),
        up_to_slot=played and outside_assignments(lambda r:r['tick']<lo),
        carry=played and outside_assignments(lambda r:r['tick']<lo<r['end']),
        after_slot=played and outside_assignments(lambda r:r['tick']>=hi),
        principal_release=not same_releases,protected=slot in protected,actions=actions(base)!=actions(trial),
        other_lines=lines(base)!=lines(trial),clock=trial['tempo']!=base['tempo'],registration=trial['registration']!=base['registration'],
        source=log['reference']!=base['midi'],metadata=bool(metadata),omissions=base['omit']!=trial['omit'],
        idle_midi=not played and base['midi']!=trial['midi'],idle_ledger=not played and base['ledger']!=trial['ledger'])
    match=not any(changes.values()) and not any(lost.values())
    scheduled=not any(v for k,v in changes.items() if k not in ('idle_ledger','other_lines')) and not any(lost.values())
    valid=(b['judge'] and b['physical'] and b['complete']==b['opportunities'] and
           (not played or witness['played'] and base['midi']!=trial['midi']) and (arm=='active' or not played))
    scheduled=bool(scheduled and valid)
    safe=bool(match and valid)
    reasons=[x['reason'] for x in log.get('declines',[])]
    return dict(row,isolated=safe,schedule=scheduled,same_outside=match,before=a,after=b,slot=slot,witness=witness,
        judge=trial['judge'],reasons=reasons,changes=changes,lost=lost,meta=metadata,
        dropped=sum(dropped.values()),added=sum(added.values()),refingered=refinger)


def group(items):
    def roll(key):
        t=Counter()
        for row in items:
            if key in row:t.update(row[key])
        return dict(t)
    return dict(n=len(items),isolated=sum(r['isolated'] for r in items),schedule=sum(r.get('schedule',False) for r in items),
        status=Counter(r['status'] for r in items),judge=Counter(r.get('judge','none') for r in items),
        idle_exact=sum(r.get('midi') and r['midi']==r['plain'] and not r['changes']['rows'] for r in items if 'changes' in r),
        lost=roll('lost'),changed=roll('changes'),before=roll('before'),after=roll('after'),
        declined_slots=Counter(s for r in items if r['status']=='declined' for s in r['reasons']),
        dropped=sum(r.get('dropped',0) for r in items),added=sum(r.get('added',0) for r in items))


def inspect(name,pin):
    stem=Path(name).name
    raw=(DATA/(stem+'.json')).read_bytes()
    doc=json.loads(raw)
    assert doc['archive']==pin and doc['frozen']==FROZEN and doc['driver']==sha((HERE/'read48.py').read_bytes())
    records=doc['records']
    out=[]
    summary=Counter()
    for (i,j,d),rec in zip(jobs(),records,strict=True):
        assert rec['index']==i
        if 'rows' in rec['plain']:
            summary.update(evidence(rec['plain'],j,d)[0])
        for trial,stroke in zip(rec['requests'],j['requests'],strict=True):
            out.append(pair(i,j,d,rec['plain'],trial,stroke))
    assert len(out)==88
    report=dict(archive=pin,raw=sha(raw),ordinary=dict(summary),ordinary_status=Counter(r['plain']['status'] for r in records))
    for arm in ('active','off','protected'):
        report[arm]=group([z for z in out if z['arm']==arm])
    report['applied']=group([z for z in out if z['status']=='explicit'])
    report['active_declined']=group([z for z in out if z['status']=='declined' and z['arm']=='active'])
    report['breakdown']={}
    for label in ('instrument','degree'):
        for val in sorted({z[label] for z in out}):
            rows=[z for z in out if z['arm']=='active' and z[label]==val]
            report['breakdown'][val]=dict(n=len(rows),schedule=sum(r.get('schedule',False) for r in rows),
                isolated=sum(r['isolated'] for r in rows),played=sum(r['status']=='explicit' for r in rows),
                foreign_notes=sum(r.get('changes',{}).get('contacts',False) for r in rows))
    report['explicit']=[z for z in out if z['status']=='explicit']
    report['exception']=[z for z in out if 'error' in z]
    report['modes']={}
    for mode in sorted({z['request']['mode'] for z in out if z['arm']=='active'}):
        r=[z for z in out if z['arm']=='active' and z['request']['mode']==mode]
        report['modes'][mode]=dict(requests=len(r),applied=sum(z['status']=='explicit' for z in r),
          isolated_applied=sum(z['isolated'] and z['status']=='explicit' for z in r),
          scheduled_applied=sum(z.get('schedule',False) and z['status']=='explicit' for z in r))
    (DATA/(stem+'-pairs.json')).write_bytes(encode(out))
    with (HERE/(stem+'.csv')).open('w',newline='') as stream:
        w=csv.writer(stream,lineterminator='\n')
        w.writerow('index instrument degree arm mode requested event status judge scheduled isolated changed dropped added refingered lost_marks lost_binds lost_joins lost_ties lost80 plain_sha trial_sha'.split())
        for r in out:
            w.writerow([r['index'],r['instrument'],r['degree'],r['arm'],r['request']['mode'],r['request'].get('event'),
                r.get('slot'),r['status'],r.get('judge',r.get('error')),int(r.get('schedule',False)),int(r['isolated']),
                ' '.join(k for k,v in r.get('changes',{}).items() if v),r.get('dropped'),r.get('added'),r.get('refingered'),
                *[r.get('lost',{}).get(k) for k in ('marks','binds','ok','held','ms80')],r['plain'],r['midi']])
    print(stem,'plain',report['ordinary'])
    for key in ('active','off','protected','applied','active_declined'):
        r=report[key]
        print(key,'total',r['n'],'isolated',r['isolated'],'schedule',r['schedule'],'idle',r['idle_exact'],'lost',r['lost'],'judges',r['judge'])
    print('exceptions',len(report['exception']),'played',[(r['index'],r['request']['mode'],r['slot'],r['isolated']) for r in report['explicit']])
    return records,report


if __name__=='__main__':
    result=dict(analysis=sha(Path(__file__).read_bytes()),capture=sha((HERE/'read48.py').read_bytes()),frozen=FROZEN)
    prior,result['R047']=inspect(*next(iter(ARCHIVES.items())))
    if len(sys.argv)>1:
        new,result['R048']=inspect(*sys.argv[1:])
        result['same_execution']=[dict(index=i,request=x['log']['mode'],identical=x['rows']==y['rows'] and x['midi']==y['midi'])
            for i,(a,b) in enumerate(zip(prior,new,strict=True)) for x,y in zip(a['requests'],b['requests'],strict=True)
            if x['status']==y['status']=='explicit']
        result['plain_differences']={i:[k for k in x['plain'] if x['plain'][k]!=y['plain'].get(k)] for i,(x,y) in
                 enumerate(zip(prior,new,strict=True)) if x['plain']!=y['plain']}
        print('ordinary differences',result['plain_differences'])
        (HERE/'results.json').write_text(json.dumps(result,indent=1)+'\n')
