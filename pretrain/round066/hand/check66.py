"""Replay the decision from signed weights and verify the sounding intersection of three keys."""
from pathlib import Path
from collections import Counter
import sys,json,math
import numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from capture66 import earlier,pan,spec,jobs,get,cells,delta,coverage,keys
from inventory66 import aggregate
from check65 import verify,timing,clock
def releases(r,cfg,stats):
    from r066 import hold66
    ns=pan.keys(r['rows'])
    ms=clock(r)
    ends={(t,m):u for t,u,m,h in ns if h==2}
    model=json.loads((D.parent/'release/ring66.json').read_bytes())
    edits=[]
    for s,f in cells(r):
        e=s['event']
        ts=f['times'];pitches=f['pitches']
        unit=round(ms(ts[0],ts[0]+1)*960000)
        hold66.verify(cfg['seed'],e,f,ns,unit,round(960*s['t']),round(960*(s['t']+s['d'])))
        draws=np.random.default_rng([cfg['seed'],e,66017]).random(len(ts))
        if e>=f.get('dry66',e+1):stats['shortened']+=1
        for row in f['ring66']:
            stats['eligible']+=1
            j=row['index']
            x,y,z=group=pitches[j-2:j+1]
            a,b,c=times=ts[j-2:j+1]
            assert 3<=y-x<=9 and 3<=z-y<=9 and z-x<12 and j<len(ts)-3
            assert min(ms(a,b),ms(b,c))>=63 and ms(a,c)<=240
            assert all(t not in times for t,m in f['extra62'])
            h=[1,1,0,0,(y-x)/5,(z-y)/5,1]
            score=1/(1+math.exp(-sum(u*v for u,v in zip(model['q'],h,strict=True))*model['s']))
            assert score==row['score'] and draws[j]==row['draw']
            if 'edits' not in row:
                stats[row['trials'][-1]if row['trials']else 'passedOver']+=1
                continue
            stats['extended']+=1
            stats['level'+str(row['level'])]+=1
            assert draws[j]<score
            hold=ms(c,min(ends[p]for p in zip(times,group,strict=True)))
            assert hold>=32
            stop=row['edits'][0][3]
            assert ms(stop,ts[-3])>=56 and 32<=ms(c,stop)<444.2
            stats['alteredKeys']+=len(row['edits'])
            edits.append(dict(event=e,index=j,pitches=group,at=round(ms(0,c),3),
                             together=round(hold,3),changes=row['edits']))
    return edits

def compare(k):
    stats=Counter();warnings=[];problems=[];logs=[];changes=Counter();guide=Counter()
    left=get('065',k);right=get('066',k)
    for (idx,arm,cfg),a,b in zip(jobs(k),left,right,strict=True):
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
        guide.update(verify(b,cfg))
        stats.update(dict(contacts=data['contacts'],groups=data['groups'],verified=data['verified'],
            upper=len(data['extra']),priorUpper=prev.get('joined',0) if prev else 0,bridge=bool(now.get('bridge'))))
        edits=releases(b,cfg,stats)
        def ends(r):return {(t,m,h):u for t,u,m,h in pan.keys(r['rows'])}
        same=False
        if prev:
            old,new=map(ends,(a,b))
            same=old.keys()==new.keys()and not z['tempo']
            if diff and same:
                stats['onlyReleases']+=1
                for row in edits:
                    for t,m,u,v in row['changes']:
                        if old.get((t,m,2))!=u:note('other contact',t,m,u)
                        old[t,m,2]=v
                if old!=new:note('unexplained key off',len(set(old.items())^set(new.items())))
            elif diff:stats['changedAttacks']+=1
        if edits and not diff:note('silent')
        logs.append(dict(job=name,mode=now['mode'],bridge=now['bridge'],delta=z,sameAttacks=same,
                         ending=(b['trace'].get('ending')or{}).get('mode'),edits=edits))
    report=dict(panel=k,archive=spec('066')['after_sha256'],parent=spec('065')['after_sha256'],summary=stats,
                changes=changes,problems=problems,warnings=warnings,guide=guide,rolls=logs,
                before=aggregate(left),after=aggregate(right))
    (D/(k+'.json')).write_text(json.dumps(report,indent=1,allow_nan=False)+'\n')
    print(k,len(problems),problems[:3],stats,changes,flush=True)

if __name__=='__main__':
    earlier.init('066')
    for k in (sys.argv[1:]or keys):compare(k)
