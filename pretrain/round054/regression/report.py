"""Group every call by delivery. Check both musical and physical preservation."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from capture import *
from collections import defaultdict
from copy import deepcopy

oldpath=old['model']
newpath=sys.argv[1]
pin=sys.argv[2]
arms={'old':oldpath,'normal':newpath,'plain':newpath}
files={arm:LOCAL/f'{arm}-{Path(name).name}.jsonl' for arm,name in arms.items()}
def load(path):
    return [json.loads(x) for x in path.read_bytes().splitlines()]
def lower(r):
    return [t for t in r['hands'] if t['track']!=2]
def fields(a,b):
    return [k for k in ('midi','tempo','mpb','hands','acts','bass','written','marks','holds','auto','flight','bind','delayed','pinned') if a[k]!=b[k]]
def support(a,b):
    w=b['support']
    x,y,m,z=[w[k] for k in ('before','after','pitch','end')]
    assert w['reference']==a['midi']
    for key,start,scale,mask in [('acts','on',960,'m'),('hands','tick',1,'pitch')]:
        rows=deepcopy(a[key])
        target,=[r for r in rows if r[mask]==m and r['hand']=='R' and round(r[start]*scale)==x]
        target[start]=y/scale if scale==960 else y
        assert round(target['end']*scale)==z
        assert sorted(rows,key=jsonbytes)==sorted(b[key],key=jsonbytes)
    assert fields(a,b)==['midi','hands','acts']
    result={k:v for k,v in w.items() if k!='prior_observation'}
    if a['group']=='extra' and a['j']==22:
        ref=read(D.parent/'support/guards.json')
        assert a['midi']==ref['source'] and b['midi']==ref['changed']
        start,stop=w['windows'][0]
        def active(r,t,u):
            return {(n['track'],n['pitch']) for n in r['hands'] if n['tick']<=t and n['end']>=u}
        assert active(b,start,stop)=={(0,43),(2,64),(2,66),(2,71)}
        assert (2,71) not in active(a,start,stop)
        result['complete_ms']=round(millis(b,stop)-millis(b,start),3)
    return result


def millis(r,t):
    stamps=r['tempo']
    return sum((min(t,u)-x)*period for (x,period),(u,_) in zip(stamps,stamps[1:]+[[t,0]]) if x<t)/960000

def linkcheck(c,b,trace,row):
    link=trace['link']
    i=trace['wanted_roll']['event']
    host,bridge,bar,returned,m,x=[link[k] for k in ('host','left','bar','returned','m','leftPitch')]
    def contact(n,t,m):
        return n['track']==2 and n['pitch']==m and n['tick']==t
    hands=b['hands']
    before,=[n for n in hands if contact(n,host,m)]
    turn,=[n for n in hands if contact(n,bridge,x)]
    after,=[n for n in hands if contact(n,returned,m)]
    assert before['end']<bridge<bar<returned and turn['end']==link['off']
    release=millis(b,returned)-millis(b,turn['end'])
    assert abs(release-link['lead_ms'])<1e-5 and (x!=m or release>=49)
    assert any(n['track']==0 and n['tick']==bar for n in hands)
    def prefix(r):
        return [n for n in r['hands'] if n['tick']<host]
    def pitches(r,omit=False):
        result=defaultdict(list)
        for n in r['acts']:
            if n['hand']!='R':continue
            if omit and (round(n['on']*960),n['m']) in ((bridge,x),(returned,m)):continue
            result[n['event']].append(n['m'])
        return dict(result)
    source,actual=pitches(c),pitches(b,True)
    other=[j for j in sorted(set(source)|set(actual)) if source.get(j)!=actual.get(j)]
    lower_stamps=[n[k] for n in lower(c) for k in ('tick','end')]
    def diff(t):return round(millis(b,t)-millis(c,t),4)
    def hand(r):return {(n['tick'],n['pitch']):n['finger'] for n in r['hands'] if n['track']==2}
    a,z=hand(c),hand(b)
    row['cost']=dict(earlier_hand_fixed=prefix(c)==prefix(b),link_fingers=[n['finger'] for n in (before,turn,after)],
        net_attacks=len(b['hands'])-len(c['hands']),other_pitch_events=other,
        other_old=[source.get(j) for j in other],other_new=[actual.get(j) for j in other],
        common_strikes_refingered=sum(a[k]!=z[k] for k in set(a)&set(z)),
        start_drift_ms=diff(bar),arrival_drift_ms=diff(c['start']),
        max_lower_drift_ms=max(abs(diff(t)) for t in lower_stamps),
        mpb_change=[j for j,(x,y) in enumerate(zip(c['mpb'],b['mpb'],strict=True)) if x!=y])
    if prefix(c)!=prefix(b):row['issues'].append('hand before link host')

def status(t):
    return t['status'] if t else 'no offer'
def compare(a,b,c):
    trace=b.get('trace')
    row=dict(case=f"{a['group']}-{a['j']}",source=a.get('midi'),output=b.get('midi'),plain=c.get('midi'),
             physical=finger(a['hands']) if 'hands' in a else None,clock=finger([a.get('mpb'),a.get('tempo')]),
             status=status(trace),issues=[])
    err=row['issues']
    for arm,r in zip(arms,[a,b,c]):
        if r.get('bad'):err.append([arm,r['bad']])
    if err:return row
    assert c.get('skip',False)==(not a['ordinary'])
    if c.get('skip'):
        row['status']='explicit control'
        if fields(a,b):err.append(['explicit',fields(a,b)])
        return row
    if status(c['trace'])!='plain' or c['trace']['reference']!=c['midi'] or not c['trace']['explicit']:
        err.append('invalid plain trace')
    if c.get('support'):row['support']=support(a,c)
    elif fields(a,c):err.append(['plain',fields(a,c)])
    if trace:
        if trace['reference']!=c['midi'] or trace['explicit']:err.append('reference')
        row['offer']=[trace['wanted_roll'],trace['wanted_end']]
        row['reasons']=trace['attempts']
    row['difference']=fields(c,b)
    if status(trace)!='played':
        if row['difference']:err.append(['unexplained',row['difference']])
    else:
        row['delivered']={k:trace[k] for k in ('roll','link','ending') if k in trace}
        row['left_changed']=lower(c)!=lower(b)
        row['prefix_changed']=[r for r in c['hands'] if r['tick']<c['start']]!=[r for r in b['hands'] if r['tick']<c['start']]
        row['new_physical']=finger(b['hands'])
        if not row['delivered'] or b['midi']==c['midi']:err.append('silent offer')
        if not all(m in b['marks'] for m in a['marks']):err.append('lost direction')
        if c['holds']!=b['holds']:err.append('seventh slots')
        if 'bass' in row['difference']:err.append('written bass')
        if 'link' in trace:linkcheck(c,b,trace,row)
        if row['left_changed']:err.append('lower contacts')
        if set(row['delivered'])=={'ending'} and row['prefix_changed']:err.append('prefix fingers')
    if fields(a,b):
        row['output_physical']=finger(b['hands'])
        row['output_clock']=finger([b['mpb'],b['tempo']])
    return row

material={k:load(v) for k,v in files.items()}
log=dict(baseline=old['archive'],archive=pin,script=digest(Path(__file__).read_bytes()),capture=digest((D/'capture.py').read_bytes()),
         snapshots={k:digest(v.read_bytes()) for k,v in files.items()},jobs=[],extra=[])
totals={arm:defaultdict(Counter) for arm in arms}
for req,rows in zip(requests(),zip(*material.values(),strict=True),strict=True):
    group,j,cfg,degree,match=req
    for arm,r in zip(arms,rows,strict=True):
        assert (r['group'],r['j'],r['cfg'],r['script'])==(group,j,finger(cfg),log['capture'])
        assert r['archive']==(old['archive'] if arm=='old' else pin)
        if group=='extra':continue
        bucket=totals[arm][group]
        if r.get('skip'):bucket['skip']+=1;continue
        if r.get('bad'):bucket['failed']+=1;continue
        bucket['played']+=1
        if r['flight']:bucket['flight25']+=1
        if r['bind']:
            bucket.update(fixed26=1,assignments=r['pinned'],delays=int(r['delayed']))
    row=compare(*rows)
    (log['extra'] if group=='extra' else log['jobs']).append(row)
assert len(log['jobs'])==397
assert totals['old']==old['panels']
jobs=log['jobs']
log['outcomes']=totals
log['summary']=dict(standard=len(jobs),normal=Counter(r['status'] for r in jobs),
    identical=sum(r['source']==r['output'] for r in jobs),
    plain_identical=sum(r['source']==r['plain'] for r in jobs),
    reasons=Counter(y for r in jobs for y in r.get('reasons',[])),
    earlier_rolls=sum(r.get('auto',False) for r in material['old'][:-3]),
    checked_holds=sum(len(r.get('holds',[])) for r in material['old'][:-3]),
    verified_motions=sum(len(r.get('marks',[])) for r in material['old'][:-3]),
    problems=[r['case'] for r in jobs+log['extra'] if r['issues']])
print(log['summary'])
for r in jobs:
    if 'cost' in r:print(r['case'],r['cost'])
print(totals)
(D/'results.json').write_text(json.dumps(log,indent=1)+'\n')
assert not log['summary']['problems'],log['summary']['problems']
