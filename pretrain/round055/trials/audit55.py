"""Paired retained contacts, every sounded crossing and every literal 763 obligation."""
from pathlib import Path
from collections import Counter
import csv,gzip,json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from run55 import PRE,HERE,OUT,OLD,PINS,PREVIOUS,original,run54,sha,keys,fp
import report,effects
from report import audit
sys.path.insert(0,str(PRE/'round054/seams'))
import measure
run54.check(PRE/'round054/seams/measure.py','295379e92fe509af7f472289d00dc4af1f10f38e80b14c2238be02cc25a5165c')
run54.check(PRE.parent/'player/acord14.py',measure.PINS['player/acord14.py'])

def label(r):
    return r['index'],r['route'],r['arm']

def link_check(r):
    physical=r['physical']
    roll=r['trace'].get('roll') or {}
    link=r['trace'].get('link') or roll.get('seam')
    if not link:return None
    z=keys(physical['rows'])
    t,b,u,m,x=[link[p] for p in ('left','bar','returned','m','leftPitch')]
    one=[v for v in physical['rows'] if v['track']==2 and v['tick']==t and v['pitch']==x]
    after=[v for v in physical['rows'] if v['track']==2 and v['tick']==u and v['pitch']==m]
    assert len(one)==len(after)==1 and t<b<u
    assert any(a==b and h==0 for a,e,n,h in z)
    stop=one[0]['end']
    assert stop==link['off']
    f=lambda a,c:audit.length(physical['tempo'],a,c)
    if link['kind']=='repeat':
        assert stop<b and m==x and f(stop,u)>=49
    else:
        assert link['kind']=='neighbor' and b<stop<u and abs(m-x) in (1,2)
        assert any(a==link['host'] and n==m and h==2 for a,e,n,h in z)
    assert not any(t<a<u and h==2 and n in (m,x) for a,e,n,h in z)
    return dict(job=label(r),kind=link['kind'],source='roll' if roll else 'standalone',
                tick=b,left=one[0],right=after[0],gap_ms=f(stop,u),spacing_ms=f(t,u),
                before_ms=f(t,b),post_ms=f(b,u),duration_ms=f(u,after[0]['end']))

def physical_crossings(r):
    """Inspect all slots retained by each response. Preview rows cannot establish a crossing."""
    ph=r['physical']
    rows=ph['rows']
    def at(t):return round(audit.time(ph['tempo'],t)/960)
    for i in range(1,len(r['slots'])):
        prior,nextslot=r['slots'][i-1:i+1]
        prev,cur=r['structure'][i-1:i+1]
        a=nextslot['a']
        assert prior['b']==a
        base=at(a)
        old,new=prev['b'],cur['b']
        bass=next((n for n in rows if n['tick']==a and n['pitch']==new and n['track']==0),None)
        held=[n for n in rows if n['tick']<a<n['end']]
        notes=sorted(((n['pitch'],at(n['tick'])-base,at(n['end'])-base)
                       for n in rows if n['track']==2),key=lambda x:(x[1],x[0]))
        start=at(prior['a'])-base
        stop=min(450000,at(nextslot['b'])-base-61000)
        metric=measure.movements(notes,old,new,start,stop,at(bass['end'])-base if bass else 0)
        pairs=[]
        upper=[n for n in rows if n['track']==2]
        for m in sorted(set(n['pitch'] for n in upper)):
            before=[n for n in upper if n['pitch']==m and prior['a']<=n['tick']<a]
            after=[n for n in upper if n['pitch']==m and a<=n['tick']<nextslot['b']]
            if not before or not after:continue
            x=max(before,key=lambda n:n['tick'])
            y=min(after,key=lambda n:n['tick'])
            dt=at(y['tick'])-at(x['tick'])
            if dt>450000:continue
            near=[n for n in upper if x['tick']<n['tick']<y['tick'] and abs(n['pitch']-m) in (1,2)]
            pairs.append(dict(m=m,first=x,last=y,between=near,spacing_us=dt,reset_us=at(y['tick'])-at(x['end'])))
        yield dict(label=label(r),slot=i,tick=a,bass=bass,bar=cur['beat']==0,changed=old!=new,
                   held=held,pairs=pairs,predicates=sorted(metric['groups']))

def sonic(r,a):
    """Independent exact crossing with complete bass + three demanded ranks."""
    i=a['slot']
    voicings=(a['source'],a['destination'])
    ph=r['physical']
    held=a['held']
    candidates=[n for n in ph['rows'] if n['track']==2 and n['pitch']==a['root'] and n['tick']<a['join']<n['end']]
    assert candidates==([held] if held else [])
    spans=[]
    for side,(lo,hi) in enumerate([(a['start'],a['join']),(a['join'],a['stop'])]):
        s=r['structure'][i+side]
        want={(0,s['b'])}|{(2,m) for m in voicings[side]}
        segs=[]
        if held:
            times=sorted({lo,hi}|{t for n in ph['rows'] for t in (n['tick'],n['end']) if lo<t<hi})
            for u,v in zip(times,times[1:]):
                if not held['tick']<=u<v<=held['end']:continue
                active={(n['track'],n['pitch']) for n in ph['rows'] if n['tick']<=u and v<=n['end']}
                if want<=active:
                    if segs and segs[-1][1]==u:segs[-1][1]=v
                    else:segs.append([u,v])
        best=max((audit.length(ph['tempo'],u,v) for u,v in segs),default=0)
        if a['ok']:assert abs(best-a['overlap'][side])<1e-6
        spans.append(dict(complete=segs,ms=best))
    return dict(job=label(r),slot=i,root=a['root'],tick=a['join'],contact=held,
                checks=a['issues'],native=a['native'],legal=a['ok'],spans=spans,ms80=a['ms80'])

def support_list(job,r):
    return [sonic(r,a) for a in report.joins(job,r)]

def summarize(pairs):
    return dict(joins=len(pairs),legal=sum(x['legal'] for x in pairs),held=sum(bool(x['contact']) for x in pairs),
        ms80=sum(x['ms80'] for x in pairs),missing=sum(x['native']=='missing' for x in pairs))

def changes(old,new):
    for a,b in zip(old,new,strict=True):
        assert a['slot']==b['slot'] and a['tick']==b['tick']
        prior=[s['ms'] for s in a['spans']]
        now=[s['ms'] for s in b['spans']]
        yield dict(job=b['job'],slot=b['slot'],prior=prior,now=now,
            lost=a['legal'] and not b['legal'],gained=not a['legal'] and b['legal'],
            lost80=a['ms80'] and not b['ms80'],gained80=not a['ms80'] and b['ms80'],
            lost_side=[k for k,(u,v) in enumerate(zip(prior,now)) if min(u,80)>v+1e-8])

def checked(a,r,errors):
    tr=r['trace']
    actual=r.get('flow') or {}
    end=r.get('ending') or {}
    notes=end.get('issues',[])+actual.get('issues',[])
    if end.get('mode')=='spread':
        report.validated_spread(r,a)
        notes=[z for z in notes if z!='changed spread pitches or releases']
    cmp=report.compare(a,r)
    if tr.get('reference',r['midi'])!=a['midi']:notes.append('wrong reference')
    if any(cmp[k] for k in ('registration','written','past','cut','lost_marks')):notes.append('prior or literal loss')
    if r['status']!='played' and any(cmp[k] for k in ('midi','fingers','clock','performed','delay')):notes.append('altered decline')
    if r['status']=='played' and not cmp['performed']:notes.append('unheard change')
    if r['parallel'] or r['unprepared']:notes.append('counterpoint')
    if r['arm']=='over_cut' and r['status']=='played':notes.append('crossed cut')
    if r['route']=='lead' and end:notes.append('preview ending')
    if actual and r['arm']!='ordinary' and (tr['roll']['mode']!=r['arm'] or actual['slots']!=[0,1]):notes.append('request')
    if end and r['arm']!='ordinary' and end['mode']!=r['arm']:notes.append('ending')
    if end and not actual and not tr.get('link') and any(cmp[k] for k in
            ('lower','lower_fingers','other_upper','other_assignments','clock')):notes.append('changed prefix')
    for m in notes:errors.append([*label(r),m])
    return cmp

def inventory(data,panel):
    plain={}
    issues=[]
    support=[]
    crossings=[]
    links=[]
    guards=[]
    logged=[]
    waves=Counter()
    costs=[]
    for r in data['rows']:
        i,route,arm=label(r)
        if 'midi' not in r:
            issues.append([*label(r),r.get('reason','refused')]);continue
        if arm=='plain':plain[i,route]=r
        if (i,route) not in plain:
            issues.append([*label(r),'no control']);continue
        base=plain[i,route]
        job=panel[i]
        pair=checked(base,r,issues)
        actual=support_list(job,r)
        support.extend(actual)
        crossings.extend(physical_crossings(r))
        link=link_check(r)
        if link:links.append(link)
        guards.extend(changes(support_list(job,base),actual))
        if r['flow']:
            costs.append(effects.delta(base,r))
            if r['trace']['roll']['mode']=='wave':
                weights=json.loads((PRE/'round054/rhythm/rhythm54.json').read_bytes())
                waves.update(effects.wave(r,job['jobs'][route]['seed'],weights))
        logged.append(dict(job=label(r),status=r['status'],**pair))
    return dict(crossings=crossings,support=support,links=links,guards=guards,logged=logged,
                issues=issues,waves=waves,costs=costs)

def stats(data,analysis):
    rows=data['rows']
    crossings=analysis['crossings']
    costs=analysis['costs']
    return dict(status=Counter(r['status'] for r in rows),issues=analysis['issues'],support=summarize(analysis['support']),
        links=analysis['links'],rolls=Counter(r['trace']['roll']['mode'] for r in rows if r.get('flow')),
        endings=Counter(r['ending']['mode'] for r in rows if r.get('ending')),
        waves=analysis['waves'],crossings=len(crossings),held_keys=sum(len(x['held']) for x in crossings),
        pairs=sum(len(x['pairs']) for x in crossings),predicates=Counter(k for x in crossings for k in x['predicates']),
        gains=[x for x in analysis['guards'] if x['gained80'] or x['gained']],
        losses=[x for x in analysis['guards'] if x['lost80'] or x['lost'] or x['lost_side']],
        roll_costs={k:sum(r[k] for r in costs) for k in ('bass_ticks','bass_release','outside_binds','new_missing',
           'old_destinations_no_longer_struck','beyond_multiset')},
        route={s:Counter(r['arm'] for r in rows if r['route']==s and r.get('status')=='played')
               for s in ('single','whole','lead','return_')},
        marks=sum(len(r.get('literal',[])) for r in rows),
        reasons=Counter(str(r['trace'].get('attempts') or ['no candidate']) for r in rows if r['status']=='declined'))

def baseline():
    panel=run54.locked()
    old=original()
    return panel,old,inventory(old,panel)

def main():
    panel,old,left=baseline()
    stem=Path(sys.argv[1]).name
    packed=OUT/(stem+'.json.gz')
    raw=gzip.decompress(packed.read_bytes())
    new=json.loads(raw)
    assert new['method']==PINS[OLD/'run54.py'] and new['lock']==run54.PIN
    assert [label(x) for x in old['rows']]==[label(x) for x in new['rows']]
    right=inventory(new,panel)
    summary=[]
    for a,b in zip(old['rows'],new['rows'],strict=True):
        i,route,arm=label(b)
        r=dict(index=i,route=route,arm=arm,old=a['status'],new=b['status'])
        if 'midi' in b:
            r.update(report.compare(a,b),sha=b['midi'],previous=a['midi'],
                older_attempts=a['trace'].get('attempts'),attempts=b['trace'].get('attempts'))
        summary.append(r)
    pairs=list(changes(left['support'],right['support'])) if len(left['support'])==len(right['support']) else []
    result=dict(old=stats(old,left),new=stats(new,right),changed=[x for x in summary if x.get('midi')
        or x.get('fingers') or x['old']!=x['new']],archive=new['archive'],lock=new['lock'],capture=sha(raw),
        runner=sha((HERE/'run55.py').read_bytes()),auditor=sha(Path(__file__).read_bytes()),
        costs=Counter(k for x in summary for k in ('midi','fingers','past','performed','clock',
           'lost_marks','lower','written','registration') if x.get(k)),
        gains=[x for x in pairs if x['gained80'] or x['gained']],
        losses=[x for x in pairs if x['lost80'] or x['lost'] or x['lost_side']])
    for ext,records in (('cases',summary),('sevenths',left['support']+right['support'])):
        if ext=='sevenths':
            for i,r in enumerate(records):r['archive']='R054' if i<len(left['support']) else 'R055'
        with (HERE/(stem+'-'+ext+'.csv')).open('w',newline='') as f:
            w=csv.DictWriter(f,list(dict.fromkeys(k for r in records for k in r)))
            w.writeheader()
            w.writerows(records)
    (OUT/(stem+'-crossings.json.gz')).write_bytes(gzip.compress(
        json.dumps(dict(old=left,new=right),sort_keys=True).encode(),mtime=0))
    (HERE/(stem+'.json')).write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
    print(result['new'],result['costs'],len(result['changed']))

if __name__=='__main__':main()
