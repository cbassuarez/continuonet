"""Pair delivered reader calls and reconstruct the elapsed-time stream from MIDI."""
from pathlib import Path
from collections import Counter,defaultdict
import json,sys
from statistics import median
import numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from capture65 import earlier,pan,spec,jobs,get,cells
from audit64 import verify
import math
from motion.audit import delta,coverage,clock,hits,start,stop,recompute
def timing(r,cfg):
    from r063.motor63 import shape,freedom,SECOND
    from r060.motion60 import gap as spacing
    from r062.law62 import law
    ns=pan.keys(r['rows'])
    ms=clock(r)
    stamp=lambda tick:round(ms(0,tick)*SECOND/1000)
    tr=r['trace']['roll']
    keys=[];lead=[];seen=[];alltimes=[];across=[];extras=[];vetoes=0;tested=0
    intent=tr['event']
    age=None
    forecasts=0
    entries=[]
    decoded=json.loads((D.parent/'size/onset65.json').read_bytes())
    x=decoded['join']
    lift=math.exp(x['codes'][1]*x['scale'])
    y=decoded['triple']
    fullness=1/(1+math.exp(-sum(y['codes'])*y['scale']))
    for s,v in zip(r['slots'],r['lines'],strict=True):
        f=v.get('flow54')
        if not f:continue
        i=s['event']
        groups=defaultdict(list)
        crossing=f.get('outgoing')or{}
        for t,u,m in hits(ns,s):
            assert m%12 in s['pcs']or(t==crossing.get('left')and crossing['kind']=='neighbor')
            groups[t].append(m)
        times=sorted(groups)
        assert times==f['times'] and f['history62']==seen[-8:] and len(times)>=6
        if alltimes:
            across.append(ms(alltimes[-1],times[0]))
            assert f['from_pitch']==lead[-1]
        else:
            age=stamp(start(s))
            assert times[0]==start(s) and f['from_pitch']is None
            ideal=age
        # At a change of tempo tick rounding must use the NEW tempo.
        unit=stamp(start(s)+1)-stamp(start(s))
        boundary=stamp(stop(s))
        first=len(alltimes)
        recent=[stamp(t)for t in alltimes[-4:]]
        history=recent.copy()
        if i==intent+1 and tr.get('bridge')=='repeat':history=[]
        budget=[]
        for k in range(len(times)):
            tick=start(s)+round((ideal-stamp(start(s)))/unit)
            budget.append(tick)
            history=(history+[stamp(tick)])[-4:]
            prior=[(v-u)/SECOND for u,v in zip(history,history[1:])]
            ideal+=round(spacing(cfg['seed'],intent,tr['mode'],first+k,prior)*SECOND)
        assert shape(cfg['seed'],intent,tr['mode'],budget,unit,stamp(times[0]),first,recent,age,freedom(f))==times
        assert times[0]==budget[0] and times[-1]==budget[-1]
        picks=np.random.default_rng([cfg['seed'],i,62236]).random(len(times))
        additions=[]
        for j,(t,m)in enumerate(zip(times,f['pitches'],strict=True)):
            now=stamp(t)
            assert abs(stamp(budget[j])-now)<=.058*SECOND+unit
            group=sorted(groups[t])
            assert m in group and len(group)==len(set(group))<=(3 if j==0 else 2)
            if seen and set(seen[-1])&set(group):assert j==0 and f['incoming']['kind']=='repeat'
            if j==0:
                new=f['entry65']
                lower=[(a,b)for a,b,key,h in ns if h==0 and key==s['b'] and a==start(s)]
                delay=ms(start(s),t)
                ok=bool(len(seen)>=3 and not f.get('incoming') and lower and 77<=across[-1]<=236 and 0<=delay<=120)
                assert ok==(new is not None)
                if not ok:assert len(group)==1
                else:
                    raw=recompute(law(),seen)
                    join=raw*lift/(1-raw+raw*lift)
                    trio=join*fullness
                    want=3 if picks[0]<trio else 2 if picks[0]<join else 1
                    assert new['draw']==picks[0] and new['want']==want and len(group)<=want
                    assert new['sizes']==''.join(str(len(v))for v in seen[-8:])
                    for name,x in [('prior',raw),('join',join),('three',trio)]:
                        assert abs(new[name]-x)<1.e-12
                    assert not set(group)&set(seen[-1]) and f['pitches'][1] not in group
                    assert len(set(m%12 for m in group))==len(group)
                    assert group[-1]-group[0]<=12 and all(x+3<=y for x,y in zip(group,group[1:]))
                    if len(group)==3:assert set(v%12 for v in group)==set(v%12 for v in s['voicing'])
                    sounding=min(u for a,u,m0 in hits(ns,s) if a==t)
                    held=ms(t,min(lower[0][1],sounding))
                    if len(group)>1:assert held>=32
                    entries.append(dict(event=i,t=t,at=ms(0,t),lastGap=across[-1],delay=delay,hold=held,
                         bass=s['b'],pitches=group,next=f['pitches'][1],lead=m,**new))
            elif len(seen)>=3 and j<len(times)-(3 if crossing else 1):
                tested+=1
                chance=recompute(law(),seen)
                if picks[j]<chance:vetoes+=int(len(group)==1)
                else:assert len(group)==1
            else:assert len(group)==1
            if len(group)>1:
                if len(group)==2:assert 3<=group[1]-group[0]<=8
                assert all(ms(t,u)>=32 for a,u,h in hits(ns,s) if a==t)
                for x in sorted(set(group)-{m}):
                    additions.append([t,x]);extras.append([i,t,x])
            forecasts+=1
            lead.append(m);keys+=group;alltimes.append(t);seen.append(group)
        assert additions==f['extra62']
        if i!=intent+tr['count']-1:
            if ideal<boundary:ideal=boundary+round(.006*SECOND+.19*(boundary-ideal))
            if crossing:
                if crossing['kind']=='repeat':ideal=max(ideal,now+round(.157*SECOND))
                ideal=max(ideal,boundary+round((.023 if crossing['kind']=='neighbor'else .021)*SECOND))
            ideal=max(ideal,boundary+round(.003*SECOND))
        assert f['carry59']==[ideal,len(lead),[stamp(t)for t in alltimes[-4:]],age]
    assert len(lead)==tr['groups'] and len(extras)==tr['joined'] and len(keys)==tr['attacks']
    seq=[ms(a,b)for a,b in zip(alltimes,alltimes[1:])]
    pairs=[u+v for u,v in zip(seq,seq[1:])]
    assert min(seq)>60 and max(seq)<=236 and min(pairs)>=146
    return dict(entries=entries,contacts=len(keys),groups=len(lead),tested=tested,declined=vetoes,verified=forecasts,extra=extras,
        gaps=[min(seq),median(seq),max(seq)],sub77=sum(t<77 for t in seq),pairMin=min(pairs),seams=across)

def links(r):
    return [(s['event'],t,m)for s,f in cells(r)for t,m in zip(f['times'],f['pitches'],strict=True)]

def compare(k):
    spec65=earlier.init('065')
    stats=Counter();problems=[];warnings=[];logs=[];changes=Counter();verify64=Counter()
    for (idx,arm,cfg),a,b in zip(jobs(k),get('064',k),get('065',k),strict=True):
        name=str(idx)+'-'+arm
        assert (idx,arm)==(a['i'],a['arm'])==(b['i'],b['arm'])
        stats['calls']+=1
        def note(kind,*why):problems.append([name,kind,*why])
        if 'error'in a or 'error'in b:
            note('error',a.get('error'),b.get('error'));continue
        if a['issues'] or b['issues']:
            warnings.append([name,a['issues'],b['issues']])
            if a['issues']!=b['issues']and b['issues']:note('warning')
        diff=a['raw']!=b['raw']
        stats['changed']+=diff
        for key in ['bass','registration']:
            if a[key]!=b[key]:note(key)
        for key,fields in dict(roll=['mode','event','count','bridge'],ending=['slot','mode'],link=['event','bridge']).items():
            prior=a['trace'].get(key);now=b['trace'].get(key)
            stats['before_'+key]+=bool(prior);stats[key]+=bool(now)
            if prior and (not now or any(prior.get(t)!=now.get(t)for t in fields)):
                note('lost '+key,b['trace'].get('attempts'))
            if now and not prior:stats['added_'+key]+=1
        if 'rows'in b:coverage(b)
        z={}
        if 'rows'in b and 'rows'in a:
            z=delta(a,b)
            changes.update(z)
            for key in ('bass','registration','lost_motion','lost_prior','lost_support'):
                if z[key]:note(key)
        prev=a['trace'].get('roll');now=b['trace'].get('roll')
        if not now:
            if diff and not prev:note('outside')
            continue
        data=timing(b,cfg)
        verify64.update(verify(b,cfg))
        stats.update(dict(contacts=data['contacts'],groups=data['groups'],verified=data['verified'],
             upper=len(data['extra']),priorUpper=prev.get('joined',0) if prev else 0,bridge=bool(now.get('bridge'))))
        touched=False
        for e in data['entries']:
            got=len(e['pitches'])
            touched|=got>1
            stats['eligible']+=1
            stats['want'+str(e['want'])]+=1
            stats['got'+str(got)]+=1
            stats['wanted'+str(e['want'])+'played'+str(got)]+=1
            stats['drawChange']+=e['prior']<=e['draw']<e['join']
            stats['heardChange']+=e['prior']<=e['draw']and got>1
        stats['touched']+=touched
        same=bool(prev and links(a)==links(b) and a['tempo']==b['tempo'])
        if touched:
            stats['sameLeads']+=same
            stats['sameLeadsAndLeft']+=same and not z.get('left',1)
        logs.append(dict(job=name,midi=b['raw'],old=a['raw'],mode=now['mode'],bridge=now['bridge'],
                         sameLeads=same,delta=z,**data))
    report=dict(panel=k,archive=spec65['after_sha256'],parent=spec('064')['after_sha256'],summary=stats,
                changes=changes,problems=problems,warnings=warnings,guide=verify64,rolls=logs)
    (D/(k+'.json')).write_text(json.dumps(report,indent=1,allow_nan=False)+'\n')
    print(k,len(problems),problems[:3],stats,changes,flush=True)
if __name__=='__main__':compare(sys.argv[1])
