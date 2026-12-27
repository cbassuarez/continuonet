"""Compare complete ordinary and retained schedules rather than pairing MIDI header bytes."""
from pathlib import Path
import sys,gzip,json
from collections import Counter,defaultdict
from statistics import mean
sys.path.insert(0,str(Path(__file__).resolve().parent))
from capture56 import D,ROOT,OUT,OLD,LOCK,fp,digest,locked
NAME='rest single offbeat even late early triple split four rapid'.split()
def load(player):
    data=json.loads(gzip.decompress((OUT/(Path(player).name+'.json.gz')).read_bytes()))
    assert data['lock']==LOCK and data['script']==digest(D/'capture56.py') and len(data['rows'])==56
    return data
def ms(r,t):
    clock=r['clock']
    return sum((min(t,y)-x)*p for (x,p),(y,_) in zip(clock,clock[1:]+[[t,0]]) if x<t)/960000
def label(pos):
    if not pos:return NAME[0]
    if pos[0]>1:return NAME[2]
    if len(pos)==1:return NAME[1]
    if len(pos)==2:return NAME[3 if 5<=pos[1]<=7 else 4 if pos[1]>=8 else 5]
    if len(pos)==3:return NAME[6 if abs(pos[1]-4)+abs(pos[2]-8)<=1 else 7]
    return NAME[8 if len(pos)==4 else 9]
def hearing(stamps,x,size):
    keep=[]
    for t in stamps:
        if x<=t<x+size and (not keep or t-keep[-1]>=size*.114):keep.append(t)
    pos=sorted({min(11,round((t-x)*12/size)) for t in keep})
    return [x,label(pos),pos]
def grid(r,starts,size):
    attack=sorted({h['tick'] for h in r['hands'] if h['track']==2})
    expected={x:hearing(attack,x,size) for x in starts}
    rows=[v for seq in r['hearing'] for v in seq]
    actual={v[0]:v for v in rows}
    return dict(n=len(expected),heard=len(rows),duplicated=len(rows)-len(actual),
        matched=sum(actual.get(x)==v for x,v in expected.items()),
        missed=sorted(expected.keys()-actual.keys()),extra=sorted(actual.keys()-expected.keys()),
        mismatch=[[expected[x],actual[x]] for x in expected if x in actual and expected[x]!=actual[x]])
def fullbars(r):
    start=round(960*r['pickup'])
    stop=r['cut']
    return list(range(start,stop-2879,2880))
def measures(r):
    unit=1440 if r['sig']=='6/8' else 960
    assert r['meter']==list(map(int,r['sig'].split('/')))
    assert all(t['meter']==r['sig'] and t['pulse_q']==unit/960 for t in r['metric'])
    spans=sorted(set([0,r['cut']]+[round(s['t']*960) for s in r['slots'] if s['beat']==0]))
    starts=[t for a,b in zip(spans,spans[1:]) for t in range(a,b-unit+1,unit)]
    compared=grid(r,starts,unit)
    old=grid(r,range(0,r['cut']-959,960),960)
    bars=fullbars(r)
    upper={h['tick'] for h in r['hands'] if h['track']==2}
    hits=[sum(any(abs(t-a-d)<=120 for t in upper) for a in bars) for d in (960,1440,1920)]
    return dict(written=compared,quarter=old,bars=len(bars),hits=hits,
                score=(hits[1]-.5*(hits[0]+hits[2]))/len(bars))
def strikes(r,h=2):
    return [(x['tick'],x['pitch']) for x in r['hands'] if x['track']==h]
def marked(r):
    notes=set(strikes(r))
    ends={(n['end'],n['pitch']) for n in r['hands'] if n['track']==2}
    active=[]
    for i,j,role,k,m,n in r['motions']:
        t=round(960*r['slots'][j]['t'])
        if ((t,m) in ends and (t,n) in notes and r['slots'][i]['voicing'][k]==m
                and r['slots'][j]['voicing'][k]==n):
            active.append([i,j,role,k,m,n])
    return active
def bind(r):
    return [[i,k,m] for i,k,m in r['binds'] if (round(960*r['slots'][i]['t']),m) in strikes(r)
        and r['slots'][i]['voicing'][k]==m]
def joins(r):
    findings=[]
    for j,(a,b) in enumerate(zip(r['slots'],r['slots'][1:])):
        if set(map(int,a['degrees']))!={7,6,3} or set(map(int,b['degrees']))!={8,5,3}:continue
        root=b['b']%12
        q=(b['degrees']['3']-root)%12
        assert q in (3,4)
        start,mid,end=[round(960*t) for t in (a['t'],b['t'],b['t']+b['d'])]
        A,B=a['voicing'],b['voicing']
        assert a['b']==b['b']+1 and len(A)==len(B)==3
        require=r['required'].get(str(j))
        hands=r['hands']
        errors=[]
        if not require or require['issue'] or require['faults']:errors.append('native')
        if sorted(((m-root)%12,n-m) for m,n in zip(A,B))!=[(0,0),(5,q-5),(10,-3)]:errors.append('rank')
        held=[u for u in hands if u['track']==2 and u['tick']<mid<u['end'] and u['pitch'] in A and u['pitch'] in B and u['pitch']%12==root]
        if len(held)!=1:errors.append('hold')
        spans=[]
        for slot,s,t in [(a,start,mid),(b,mid,end)]:
            if (s,slot['b']) not in strikes(r,0):errors.append('bass')
            grip={(2,k) for k in slot['voicing']}|{(0,slot['b'])}
            intervals=[]
            times=sorted({s,t}|{u[k] for u in hands for k in ('tick','end') if s<u[k]<t})
            for m in slot['voicing']:
                keys=[h for h in hands if h['track']==2 and h['pitch']==m]
                if m%12!=root and 5*sum(max(0,min(t,h['end'])-max(s,h['tick'])) for h in keys)<t-s:
                    errors.append('coverage')
            for left,right in zip(times,times[1:]):
                if not held or not held[0]['tick']<=left<right<=held[0]['end']:continue
                down={(h['track'],h['pitch']) for h in hands if h['tick']<=left<right<=h['end']}
                if not grip<=down:continue
                if intervals and intervals[-1][1]==left:intervals[-1][1]=right
                else:intervals.append([left,right])
            spans.append(round(max((ms(r,y)-ms(r,x) for x,y in intervals),default=0),4))
        findings.append(dict(slot=j,degree='V' if q==4 else 'v',ms=spans,ok=not errors,errors=errors))
    return findings
def difference(a,b):
    if a['state']!='ok' or b['state']!='ok':return dict(states=[a['state'],b['state']])
    assert a['cut']==b['cut'] and a['seed']==b['seed']
    L=lambda r:[n for n in r['hands'] if n['track']!=2]
    saw=lambda r:set((i,m) for i,k,m in bind(r))
    upperA,upperB=[Counter(strikes(r)) for r in (a,b)]
    attack=lambda r:sorted(strikes(r))
    d=dict(midi=a['midi']!=b['midi'],notes=a['notes']!=b['notes'],clock=a['clock']!=b['clock'],
        hands=a['hands']!=b['hands'],upper=attack(a)!=attack(b),added=sum((upperB-upperA).values()),
        removed=sum((upperA-upperB).values()),lower=L(a)!=L(b),bass=sorted(strikes(a,0))!=sorted(strikes(b,0)),
        forecast=a['forecast']!=b['forecast'],heard=a['hearing']!=b['hearing'],
        lost_motion=[m for m in marked(a) if m not in marked(b)],gone_bind=sorted(saw(a)-saw(b)),
        bind_unstruck=[(i,m) for i,m in sorted(saw(a)) if (round(960*b['slots'][i]['t']),m) not in upperB],
        weakened=[],lost_join=[],different_prior=a['hand']['before']!=b['hand']['before'] if b['mode']=='return_' else None)
    for u,v in zip(joins(a),joins(b),strict=True):
        assert u['slot']==v['slot'] and u['degree']==v['degree']
        if u['ok'] and not v['ok']:d['lost_join'].append(u['slot'])
        for k,(x,y) in enumerate(zip(u['ms'],v['ms'])):
            if y<min(x,80):d['weakened'].append([u['slot'],k,x,y])
    return d
def labelcase(r):return str(r['index'])+'-'+r['mode']
def totals(cases):
    out=Counter(requests=len(cases))
    for r in cases:
        if r['state']!='ok':
            out[r['state']]+=1
            continue
        m=measures(r)
        joins_r=joins(r)
        out.update(played=1,upper=len(strikes(r)),motions=len(r['motions']),delivered=len(marked(r)),
                   binds=len(r['binds']),landed=len(bind(r)),sevenths=len(joins_r),exact=sum(x['ok'] for x in joins_r),
                   supported=sum(x['ok'] and min(x['ms'])>=80 for x in joins_r),bars=m['bars'])
        for key in ('quarter','written'):
            g=m[key]
            out.update({key+'_'+n:g[n] for n in ('n','heard','matched','duplicated')})
            out.update({key+'_'+n:len(g[n]) for n in ('missed','extra','mismatch')})
    return out
def deltas(pairs):
    d=Counter()
    for x in pairs:
        if x.get('states'):d['skipped']+=1;continue
        d.update({k:int(v) for k,v in x.items() if type(v)==bool})
        d.update({k:len(v) for k,v in x.items() if type(v)==list})
        d['pairs']+=1
    return d
def overview(data):
    rows=data['rows']
    whole=[r for r in rows if r['mode']=='whole']
    stream=[r for r in rows if r['mode']!='whole']
    summary={}
    for kind,cases in [('whole',whole),('stream',stream)]:
        twins=list(zip(*[[r for r in cases if r['sig']==s] for s in ('3/4','6/8')],strict=True))
        test=[]
        for a,b in twins:
            assert a['design']==b['design'] and a['inst']==b['inst'] and a['mode']==b['mode']
            d=difference(a,b)
            if 'states' not in d:d['delta']=round(measures(b)['score']-measures(a)['score'],6)
            test.append(dict(left=labelcase(a),right=labelcase(b),**d))
        ds=[x['delta'] for x in test if 'delta' in x]
        summary[kind]=dict(summary=totals(cases),metrics={s:totals([r for r in cases if r['sig']==s]) for s in ('3/4','6/8')},
          twins=deltas(test),average=round(mean(ds),6) if ds else None,positive=sum(x>0 for x in ds),negative=sum(x<0 for x in ds),pairs=test)
    return summary
def main():
    locked()
    old=load(OLD)
    player=Path(sys.argv[1]).name if len(sys.argv)>1 else OLD
    data=load(player)
    result=dict(player=player,archive=data['archive'],prior=old['archive'],panel=LOCK,
      capture=data['script'],measure=digest(D/'measure56.py'),**overview(data))
    cases=[]
    for a,b in zip(old['rows'],data['rows'],strict=True):
        assert labelcase(a)==labelcase(b)
        summary=dict(case=labelcase(b),state=b['state'],sig=b['sig'],mode=b['mode'],design=b['design'],inst=b['inst'])
        if b['state']=='ok':
            summary.update(midi=b['midi'],hands=fp(b['hands']),meter=measures(b),marks=marked(b),
               missing_marks=[v for v in b['motions'] if v not in marked(b)],unplayed_binds=[v for v in b['binds'] if v not in bind(b)],
               joins=joins(b),hand=b['hand'],diff=difference(a,b))
        else:summary.update(why=b.get('why'),diff=difference(a,b))
        cases.append(summary)
    result['before_after']={k:deltas([c['diff'] for c in cases if cond(c)])
        for k,cond in [('whole3',lambda c:c['mode']=='whole' and c['sig']=='3/4'),('whole6',lambda c:c['mode']=='whole' and c['sig']=='6/8'),
                       ('stream',lambda c:c['mode']!='whole')]}
    result['cases']=cases
    for k in ('whole','stream'):
        print(k,result[k]['summary'],result[k]['twins'],result[k]['average'])
    print(result['before_after'])
    (D/(player+'.json')).write_text(json.dumps(result,separators=(',',':'))+'\n')
if __name__=='__main__':main()
