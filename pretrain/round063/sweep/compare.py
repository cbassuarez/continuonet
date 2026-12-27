"""Pair delivered reader calls and reconstruct the elapsed-time stream from MIDI."""
from pathlib import Path
from collections import Counter,defaultdict
import json,sys
from statistics import median
import numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from panel import recover,earlier,pan,spec,jobs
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
            assert m in group and len(group)==len(set(group))<=2
            if seen and set(seen[-1])&set(group):assert j==0 and f['incoming']['kind']=='repeat'
            if len(seen)>=3 and j>0 and j<len(times)-(3 if crossing else 1):
                tested+=1
                chance=recompute(law(),seen)
                if picks[j]<chance:vetoes+=int(len(group)==1)
                else:assert len(group)==1
            else:assert len(group)==1
            if len(group)==2:
                assert 3<=group[1]-group[0]<=8
                x,=set(group)-{m}
                assert all(ms(t,u)>=32 for a,u,h in hits(ns,s) if a==t)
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
    return dict(contacts=len(keys),groups=len(lead),tested=tested,declined=vetoes,verified=forecasts,extra=extras,
        gaps=[min(seq),median(seq),max(seq)],sub77=sum(t<77 for t in seq),pairMin=min(pairs),seams=across)
def compare(panel,version='063',parent='062'):
    p=earlier.init(version)
    old=recover(parent,panel);new=recover(version,panel)
    stats=Counter();changes=Counter();problems=[];warnings=[];motion=[];modified=[]
    for (idx,arm,cfg),a,b in zip(jobs(panel),old,new,strict=True):
        assert (idx,arm)==(a['i'],a['arm'])==(b['i'],b['arm'])
        name=str(idx)+'-'+arm;stats['jobs']+=1
        def note(what,*detail):problems.append([name,what,*detail])
        if 'error'in a or 'error'in b:
            note('error',a.get('reason'),b.get('reason'));continue
        if b.get('issues')or a.get('issues'):
            warnings.append([name,a.get('issues'),b.get('issues')])
            if a.get('issues')!=b.get('issues') and b.get('issues'):note('new issue',b['issues'])
        if a['raw']!=b['raw']:
            stats['changed']+=1
            modified.append(name)
        for k in ('bass','registration'):
            if a[k]!=b[k]:note(k)
        if 'rows'in b:
            coverage(b)
            if 'rows'in a:
                diff=delta(a,b)
                changes.update(diff)
                for k in ('bass','registration','lost_prior','lost_motion','lost_support'):
                    if diff[k]:note(k,a['prior'],b['prior'])
        else:
            if a['raw']!=b['raw'] and 'roll'not in a['trace']:note('unaccounted change')
        for k,fields in [('roll',('mode','event','count','bridge')),('ending',('mode','slot')),('link',('event','bridge'))]:
            prev=a['trace'].get(k);now=b['trace'].get(k)
            if prev:stats['previous_'+k]+=1
            if now:stats[k]+=1
            if prev and (not now or any(prev.get(f)!=now.get(f)for f in fields)):
                note('lost '+k,prev.get('mode'),prev.get('bridge'),b['trace'].get('attempts'))
            if now and not prev:stats['new_'+k]+=1
        if 'roll'in b['trace']:
            roll=timing(b,cfg)
            stats['bridge']+=bool(b['trace']['roll']['bridge'])
            stats['joined']+=len(roll['extra'])
            stats['with_join']+=bool(roll['extra'])
            stats['joined_across']+=len({v[0]for v in roll['extra']})>=2
            stats.update({k:roll[k] for k in ('contacts','groups','sub77','verified','tested','declined')})
            motion.append(dict(job=name,seed=cfg['seed'],midi=b['raw'],**roll))
    report=dict(archive=p['after_sha256'],parent=spec(parent)['after_sha256'],panel=panel,
        summary=stats,changes=changes,problems=problems,warnings=warnings,motion=motion,modified=modified)
    (D/(panel+'.json')).write_text(json.dumps(report,indent=1)+'\n')
    print(panel,stats,changes,'failures',len(problems),problems[:6],flush=True)
if __name__=='__main__':compare(*sys.argv[1:])
