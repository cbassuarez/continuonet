"""Physical evidence on the targeted panel. No searches or extra player calls."""
from pathlib import Path
from collections import Counter
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from prospect import HERE,DATA,PREV,ARCHIVES,LOCAL,FROZEN,sha,encode,jobs
import report46 as t


def read(rel):
    player=LOCAL/rel
    raw=(DATA/(player.name+'.json')).read_bytes()
    doc=json.loads(raw)
    assert doc['driver']==sha((HERE/'prospect.py').read_bytes())
    assert doc['reader']==sha((PREV/'read46.py').read_bytes())
    assert doc['archive']==sha(player.with_suffix('.zip').read_bytes())==ARCHIVES[rel]
    assert doc['frozen']==FROZEN
    observed=[t.inspect(x,p) for x,p in zip(jobs(),doc['results'],strict=True)]
    return observed,doc['results'],dict(player=player.name,archive=doc['archive'],capture=sha(raw),driver=doc['driver'],
                                reader=doc['reader'],frozen=FROZEN)


def details(a,b,p,q,delta):
    i=a['index']
    reasons=q['new'].get('rehearsal43',{}).get('refusals',[])
    attempts=Counter(x['reason'] for x in reasons)
    protected=set(a['marks'])
    prior=set(a['binds'])
    missing={tuple(r['prior']) for r in a['unkept']}
    kept=set(b['binds'])
    sites=[]
    for left,right in zip(a['joins'],b['joins'],strict=True):
        k=left['slot']
        before=[s['voicing'] for s in p['structure'][k-1:k+3]]
        after=[s['voicing'] for s in q['structure'][k-1:k+3]]
        sites.append(dict(slot=k,issues=left['issues'],remaining=right['issues'],was_correct=left['ok'],
                        now_correct=right['ok'],old_grips=before,new_grips=after,
                        probe_ticks=[left['third_delay_ticks'],right['third_delay_ticks']],
                        tied=[bool(left['held']),bool(right['held'])],
                        supported=[left['ms80'],right['ms80']],shortest_ms=[
                        round(min(left['overlap']),3),round(min(right['overlap']),3)]))
    return dict(index=i,design=a['design'],instrument=a['instrument'],degree=a['degree'],
                before=a['strict'],after=b['strict'],before_mode=a['rehearsal'],after_mode=b['rehearsal'],
                lead46=b['lead46'],attempts=attempts,marks=len(protected),
                lost=sorted(protected-set(b['marks'])),added=sorted(set(b['marks'])-protected),
                prior_errors=a['unkept'],now_errors=b['unkept'],prior_errors_resolved=sorted(missing&kept),
                valid_prior_withdrawn=sorted(prior-kept),valid_prior_kept=len(prior&kept),
                valid_new=sorted(kept-prior),original_notes=len(p['rows']),new_notes=len(q['rows']),
                bass_attacks_same=sorted((r['tick'],r['pitch']) for r in p['rows'] if r['track']==0)==
                                  sorted((r['tick'],r['pitch']) for r in q['rows'] if r['track']==0),
                lower=delta['lower'],tempo=delta['clock'],right=delta['right'],contacts=delta['contacts'],
                movement=delta['count_delta'],sites=sites)


def main():
    a,b=[read(r) for r in ARCHIVES]
    report=t.summarize(a[0])
    candidate=t.summarize(b[0])
    for result in (report,candidate):
        result['unavailable']=result['due']-result['joins']
        result['submitted']=len(result['failures'])+result['played']
        assert result['submitted']==result['requests']==32 and result['due']==96
    paired,deltas=t.contrast(a,b)
    cases=[]
    for delta in deltas:
        i=delta['index']
        if not delta['same'] or not a[0][i]['strict'] or not b[0][i]['strict'] or b[0][i]['lead46']:
            cases.append(details(a[0][i],b[0][i],a[1][i],b[1][i],delta))
    failures=[t.gaps(p,r) for r,p in zip(b[0],b[1],strict=True) if not r['strict']]
    extended=[i for i,q in enumerate(b[1]) if any(x.get('lead46') for x in q.get('new',{}).get('rehearsal43',{}).get('refusals',[]))]
    comparison=encode(dict(prior=a[0],new=b[0],paired=deltas))
    (DATA/'comparison.json').write_bytes(comparison)
    out=dict(pins=dict(prior=a[2],candidate=b[2],method=sha(Path(__file__).read_bytes()),
                  helpers={str(p.relative_to(HERE.parents[1])):sha(p.read_bytes()) for p in
                  [PREV/'report46.py',t.PREV/'measure.py',t.PREV/'pairs.py']},
                  inherited=t.PINS,comparison=sha(comparison)),r045=report,r046=candidate,paired=paired,
                  remaining=failures,extended_rejections=extended,cases=cases)
    (HERE/'results.json').write_text(json.dumps(out,indent=1)+'\n')
    for stage in report,candidate:
        print({k:stage[k] for k in ('totals','lead46','promises','kept','symbolic','literal','misses','rehearsal','unkept','whole_at_80ms') if k in stage})
    print({k:v for k,v in paired.items() if k not in ('slots','by_role','passages')})
    print('extended refusals',extended)
    for r in cases:print(r['index'],r['lead46'],r['before'],r['after'],r['tempo'],r['lower'],r['attempts'])


if __name__=='__main__':main()
