"""Reconcile both replay arms against the original verification traces."""
from collections import Counter
import json,sys
from pathlib import Path
from statistics import mean,median

sys.path.insert(0,str(Path(__file__).resolve().parent))
from pins import HERE,SEAL,OUT,PINS,check,digest,schedule,save
observed=SEAL.parent/(SEAL.name+'-verify.json')
cases=check()
seeds=schedule(cases)


def load(arm,prior):
    run=json.loads((OUT/(arm+'.json')).read_bytes())
    assert run['seal']==PINS and run['seeds']==digest(HERE/'seeds.json') and run['arm']==arm
    for i,(row,reference) in enumerate(zip(run['rows'],prior,strict=True)):
        assert i==row['index']==reference['index']
        for field in ('instrument','name','school'):
            assert row[field]==reference[field]
        for n,offers in enumerate(row['jobs']):
            baseline=reference['baseline'][n]
            planned=reference['planned'][n]
            assert not any(o['accepted'] for o in offers[:-1])
            assert len(row['jobs'])==n+1 or offers[-1]['accepted']
            limit=seeds[i][n][:1] if arm=='planner' else seeds[i][n]
            assert [o['seed'] for o in offers]==limit[:len(offers)]
            assert offers[-1]['accepted'] or len(offers)==len(limit)
            assert len(row['jobs'])==3 or not row['jobs'][-1][-1]['accepted']
            for o in offers:
                assert not o['accepted'] or o['complete'] and o['wait']<=80
                o['left_changed']=o.get('left')!=baseline['left']
                o['tempo_changed']=o.get('tempo')!=baseline['tempo']
            if arm=='rival':
                assert offers[0]['sha']==baseline['sha']
                assert all(o['proposals']==1 for o in offers)
            else:
                only,=offers
                assert only['original']==baseline['sha']
                for key,label in [('sha','sha'),('seed','seed'),('wait','ms'),('edits','finger_edits'),
                                  ('mode','mode'),('full','complete_hash'),('left','left'),('tempo','tempo'),
                                  ('refusals','refusals'),('retained','kept')]:
                    assert only[key]==planned[label],(i,n,key)
                assert only['support']==bool(planned['support'])
                assert only['resolved']==len(planned['resolved'])
                assert only['proposals']==1+len(planned['refusals'])+bool(planned['support'])
    return run['rows']


def limited(rows,budget):
    # Earlier prefixes need no rerun. No later job can alter a failed or accepted prefix.
    for row in rows:
        jobs=[]
        for offers in row['jobs']:
            jobs.append(offers[:budget])
            if not jobs[-1][-1]['accepted']:
                break
        yield dict(row,jobs=jobs)


def stats(rows):
    jobs=[offers for r in rows for offers in r['jobs']]
    calls=[o for offers in jobs for o in offers]
    good=[offers[-1] for offers in jobs if offers[-1]['accepted']]
    joins=[o for o in good if o['gap'] is not None]
    stages=[sum(job[-1]['accepted'] for job in r['jobs']) for r in rows]
    n=stages.count(3)
    count=sum(o['proposals'] for o in calls)
    cost=[sum(o['elapsed'] for o in offers) for offers in jobs]
    gaps=[o['gap'] for o in joins]
    waits=[o['wait'] for o in joins if o['wait']]
    return dict(requested_chains=len(rows),complete=n,stages=Counter(stages),
        jobs_attempted=len(jobs),jobs_unreached=3*len(rows)-len(jobs),accepted=len(good),joins=len(joins),
        resolved=sum(o['resolved'] for o in good),promises_at_stop=sum(o['owed']-o['resolved'] for o in good),
        arrivals=Counter(a for o in good for a in o['arrivals']),
        rejected_arrivals=Counter(a for o in calls if not o.get('complete') for a in o.get('arrivals',[])),
        distinct_arrival_jobs=sum(bool(offers[0]['arrivals']) for offers in jobs),
        waits=len(waits),wait_ms=sum(waits),max_wait=max(waits,default=0),
        median_gap=median(gaps) if gaps else None,max_gap=max(gaps,default=None),
        global_gap_45_250=sum(45<=g<=250 for g in gaps),no_global_gap=sum(g==0 for g in gaps),
        support=sum(o.get('support',False) for o in good),edits=sum(o['edits'] for o in good),
        changed_left=sum(o['left_changed'] for o in good),changed_clock=sum(o['tempo_changed'] for o in good),
        winners=Counter(o[-1].get('mode',str(len(o))) for o in jobs if o[-1]['accepted']),
        refusals=Counter([o['reason'] for o in calls if not o['accepted']]+
                         [r['mode'] for o in calls for r in o.get('refusals',[])]),
        proposals=count,per_requested_chain=count/len(rows),per_completed_chain=count/n if n else None,
        per_attempted_job=count/len(jobs),per_accepted_job=count/len(good) if good else None,
        elapsed_s=sum(cost),mean_job_s=mean(cost),median_job_s=median(cost),
        seconds_per_completion=sum(cost)/n if n else None)


def group(rows):
    result={'all':stats(rows)}
    for key in ('instrument','name','school'):
        result[key]={value:stats([r for r in rows if r[key]==value]) for value in sorted({r[key] for r in rows})}
    return result


def trace(rows):
    # Keep the full seed and failure record. The independent local report retains each MIDI digest.
    for r in rows:
        def brief(o):
            return {k:v for k,v in o.items() if k not in ('tempo','left','full','elapsed')}
        yield dict(index=r['index'],jobs=[[brief(o) for o in opts] for opts in r['jobs']])


def matched(rival,planner):
    # A shared job does not imply a shared predecessor. A prior accepted support
    # postponement, finger choice or seed may change future constraints.
    common=[]
    for r,p in zip(rival,planner,strict=True):
        for n,job in enumerate(r['jobs']):
            same=n==0 or r['jobs'][n-1][-1]['state']==p['jobs'][n-1][-1]['state']
            common.append((n,same,job,p['jobs'][n]))
    def measures(rows,k):
        jobs=[r[k] for r in rows]
        calls=[o for job in jobs for o in job]
        accepted=[job[-1] for job in jobs if job[-1]['accepted']]
        gaps=[o['gap'] for o in accepted if o['gap'] is not None]
        return dict(jobs=len(jobs),accepted=len(accepted),proposals=sum(o['proposals'] for o in calls),
            elapsed_s=sum(o['elapsed'] for o in calls),joins=len(gaps),waits=sum(o['wait']>0 for o in accepted),
            wait_ms=sum(o['wait'] for o in accepted),median_gap=median(gaps) if gaps else None,
            global_gap_45_250=sum(45<=v<=250 for v in gaps))
    groups=dict(reached=common,same_incoming=[q for q in common if q[1] and q[0]>0],
                accepted_joins=[q for q in common if q[0]>0 and q[2][-1]['accepted']],
                accepted_same_incoming=[q for q in common if q[0]>0 and q[1] and q[2][-1]['accepted']])
    return {name:dict(rival=measures(rows,2),planner=measures(rows,3)) for name,rows in groups.items()}


def main():
    prior=json.loads(observed.read_bytes())
    assert prior['archive']==PINS['archive'] and prior['frozen']==PINS['panel']
    assert len(prior['rows'])==48
    rival=load('rival',prior['rows'])
    planner=load('planner',prior['rows'])
    assert all(len(r['jobs'])==3 and all(j[0]['accepted'] for j in r['jobs']) for r in planner)
    for r,p in zip(rival,planner):
        for n,offers in enumerate(r['jobs']):
            assert all(o['arrivals']==p['jobs'][n][0]['arrivals'] for o in offers)
    result=dict(pins=PINS,seeds=digest(HERE/'seeds.json'),prior=digest(observed),
                rival=group(rival),planner=group(planner),matched=matched(rival,planner))
    for b in (1,2):
        subset=list(limited(rival,b))
        result['cap'+str(b)]={key:stats([r for r in subset if key in ('all',r['instrument'])])
                             for key in ('all','harpsichord','organ')}
    summary=prior['groups']['all']
    assert result['planner']['all']['waits']==summary['planned']['waits']
    assert result['planner']['all']['resolved']==summary['promised']
    for a in ('cap1','cap2','rival','planner'):
        print(a,result[a]['all'])
    save(HERE/'results.json',result)
    save(HERE/'trace.json',dict(rival=list(trace(rival)),planner=list(trace(planner))))


if __name__=='__main__':
    main()
