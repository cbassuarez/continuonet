"""Retained schedules, binding, marks, physical support and inter-job boundaries."""
from pathlib import Path
from collections import Counter
import sys,json,gzip
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[2]))
from pretrain.round056.trials.capture import info,OUT,OLD,PREV,sha,run54
import audit55 as paired
from boundaries import edges

def binds(r):
    return {(i,r['slots'][i]['a'],x['prior'][-1]) for i,x in enumerate(r['lines'][:len(r['slots'])]) if x.get('prior')}
def attacks(r,h):
    return {(n['tick'],n['pitch']) for n in r['physical']['rows'] if n['track']==h}
def marks(r):
    return {tuple(m) for m in r['literal']}
def functional(r):
    return {tuple(m[:3]) for m in r['literal']}
def summarize(data,inventory):
    result=paired.stats(data,inventory)
    result['binds']=sum(len(binds(r)) for r in data['rows'])
    result['missed']=[(paired.label(r),v) for r in data['rows'] for v in binds(r) if v[1:] not in attacks(r,2)]
    result['absent_marks']=[paired.label(r) for r in data['rows'] if r['literal']!=r['marked']]
    result['actual_binds_in_rolls']=sum(c['new_binds'] for c in inventory['costs'])
    result['prior_binds_in_rolls']=sum(c['old_binds'] for c in inventory['costs'])
    result['provisional_spreads']=sum(bool(r['ending'] and r['ending']['issues']) for r in data['rows'])
    return result

def main():
    old,player,meta=info()
    panel=run54.locked()
    raw=gzip.decompress((OUT/(player.name+'.json.gz')).read_bytes())
    new=json.loads(raw)
    assert new['archive']==meta['after_sha256']
    assert new['lock']==old['lock']==run54.PIN and new['method']==old['method']
    assert len(new['rows'])==len(old['rows'])==318
    bad=[(paired.label(r),r.get('reason','unknown')) for r in new['rows'] if 'midi' not in r]
    assert not bad,bad
    inventories=[paired.inventory(d,panel) for d in (old,new)]
    stats=[summarize(d,a) for d,a in zip((old,new),inventories)]
    prior=json.loads((OLD/(PREV+'.json')).read_bytes())['new']
    assert all(json.loads(json.dumps(stats[0][k]))==v for k,v in prior.items())
    summaries=[]
    for a,b in zip(old['rows'],new['rows'],strict=True):
        key=paired.label(a)
        assert paired.label(b)==key
        j,route,arm=key
        cfg=panel[j]['jobs'][route]
        lost=sorted(binds(a)-binds(b))
        removed=[item for item in lost if item[1:] not in attacks(b,2)]
        changes=paired.report.compare(a,b)
        row=dict(job=key,meter=cfg['meter'],old=a['status'],new=b['status'],status=a['status']!=b['status'],
             old_sha=a['midi'],new_sha=b['midi'],lost_bind=lost,unstruck=removed,
             new_bind=sorted(binds(b)-binds(a)),bass_attacks=attacks(a,0)!=attacks(b,0),
             rh_delta=len(attacks(b,2))-len(attacks(a,2)),lost_exact=sorted(marks(a)-marks(b)),
             lost_function=sorted(functional(a)-functional(b)),added_marks=sorted(marks(b)-marks(a)),
             base_changed=a['trace'].get('reference',a['midi'])!=b['trace'].get('reference',b['midi']),
             attempts=b['trace'].get('attempts'),old_attempts=a['trace'].get('attempts'),**changes)
        summaries.append(row)
    diffs=list(paired.changes(*(a['support'] for a in inventories)))
    assert len(diffs)==128 and all(a['job']==b['job'] for a,b in zip(*(a['support'] for a in inventories)))
    incoming=[edges(d) for d in (old,new)]
    assert len(incoming[0])==len(incoming[1])==24
    stream=[b['label'] for a,b in zip(*incoming) if a!=b]
    measures=('midi','performed','fingers','lower','lower_fingers','written','registration','past','delay','clock',
                'bass_attacks','lost_bind','new_bind','unstruck','lost_exact','added_marks','lost_function','status','base_changed')
    def count(rows):
        return dict(n=len(rows),upper_delta=sum(x['rh_delta'] for x in rows),
                   **{k:sum(bool(x[k]) for x in rows) for k in measures})
    result=dict(meta=meta,lock=new['lock'],method=new['method'],capture=sha(raw),
        code={k:sha((D/k).read_bytes()) for k in ('capture.py','verify56.py')},
        old=stats[0],new=stats[1],handoff=stream,cost=count(summaries),
        meters={met:count([x for x in summaries if x['meter']==met]) for met in ('3/4','4/4','6/8')},
        gains=[x for x in diffs if x['gained80'] or x['gained']],
        losses=[x for x in diffs if x['lost80'] or x['lost'] or x['lost_side']],
        changed=[x for x in summaries if any(x[k] for k in measures)])
    (OUT/'verified.json.gz').write_bytes(gzip.compress(run54.encode(dict(rows=summaries,diffs=diffs,
        inventories=inventories,incoming=incoming)),mtime=0))
    (D/'results.json').write_text(json.dumps(result,indent=1,allow_nan=False)+'\n')
    print('old/new',[(s['status'],s['support'],s['marks'],s['binds'],s['missed'],s['issues']) for s in stats])
    print('paired',result['cost'],'losses',result['losses'],'gains',len(result['gains']))
if __name__=='__main__':main()
