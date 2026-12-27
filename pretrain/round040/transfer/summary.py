"""Report the locked transfer and distinguish exact milliseconds from implementation rounding."""
from collections import Counter
from pathlib import Path
import json
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from capture import HERE,LOCAL,digest
from candidate import DEST,REFERENCE
import baseline


def summarize(group):
    def counts(key):
        return sum(bool(t[key]) for t in group)
    changes=[r for r in group if r['played']]
    return dict(requests=len(group),designs=len({v['design'] for v in group}),
                complete=counts('complete'),proposed=counts('offered'),attempts=sum(x['attempts'] for x in group),
                played=len(changes),changed_designs=len({v['design'] for v in changes}),
                unchanged=len(group)-len(changes),extra=sum(x['added'] for x in changes),
                literal_ms=sum(x['literal_ms'] for x in changes))


def positions(pairs):
    return dict(arrivals=len(pairs),requests=len({v['index'] for v,s in pairs}),
                designs=len({v['design'] for v,s in pairs}))


def main():
    panel,base,pins=baseline.load(REFERENCE)
    raw=(LOCAL/'verified.json').read_bytes()
    checked=json.loads(raw)
    records=checked['results']
    ref=checked['pins']
    assert all(ref[k]==v for k,v in pins.items())
    assert ref['check']==digest((HERE/'check40.py').read_bytes())
    assert ref['run']==digest((HERE/'candidate.py').read_bytes())
    data=DEST.read_bytes()
    assert ref['candidate_results']==digest(data)
    target=json.loads(data)['results']
    assert len(records)==128 and all('failure' not in t for t in records)
    changes=[t for t in records if t['played']]
    old=[(r,s) for r,p in zip(records,base,strict=True) for s in p['audit']['joins']]
    new=[(r,s) for r,p in zip(records,target,strict=True) for s in p['audit']['joins']]
    for (r,a),(s,b) in zip(old,new,strict=True):
        assert r==s and a['issues']==b['issues'] and a['slot']==b['slot']
        assert a['target_probe']==b['target_probe'] and a['approach_probe']==b['approach_probe']
        assert a['mode']==b['mode'] and a['held']==b['held']
        if r.get('slot')!=a['slot']:assert a==b
    for r in changes:
        rate=next(v for x,v in base[r['index']]['clock'][::-1] if x<=r['start'])
        notes=target[r['index']]['tag']['route']['notes']
        joint=max(r['host'][0],r['support'][0])
        actual_settle=(notes[0][1]-joint)*rate
        actual_final=(notes[-1][1]-notes[-1][0])*rate
        r['time_numerators']=dict(denominator_per_ms=960000,settle=actual_settle,final=actual_final,
                                  shift=r['ticks']*rate,microseconds_per_quarter=rate)
        r['settled_ms']=round(actual_settle/960000,9)
        r['final_ms']=round(actual_final/960000,9)
        r['shift_ms']=round(r['ticks']*rate/960000,9)
        r['settling_ok']=actual_settle>=150*960000
        r['return_ok']=actual_final>=100*960000
        r['literal_ms']=r['settling_ok'] and r['return_ok']
        assert actual_settle+rate/2>=150*960000 and actual_final+rate/2>=100*960000
        r['notes']=notes
        r['original']=target[r['index']]['tag']['route']['original']
        r['outer_changes_ticks']=[notes[0][0]-r['original'][0][1],notes[-1][1]-r['original'][-1][2]]
        r['first_ioi_change_ticks']=(notes[1][0]-notes[0][0])-(r['original'][1][1]-r['original'][0][1])
    totals=summarize(records)
    positions_tried={(r['index'],o['slot']) for r in target for o in r['return_trace']['tries']}
    totals.update(ordinary_played=len(target),offers=sum(x['offered'] for x in records),
                  tried_sites=len(positions_tried),failed_probes=sum(r['attempts'] for r in records)-len(changes),
                  no_play_after_try=sum(not r['played'] and bool(r['attempts']) for r in records),
                  played_second=sum(r['attempts']==2 for r in changes),
                  unmarked_changes=0,new_incomplete=0,
                  admissions_by_shape=Counter(r['design'] for r in changes),
                  correct_joins=sum(not s['issues'] for r,s in new),
                  faults=Counter(x for r,s in new for x in s['issues']),
                  initial_active=positions([(r,s) for r,s in old if s['before']]),
                  reserved=positions([(r,s) for r,s in old if s['reserved']]),
                  reserved_initial_active=positions([(r,s) for r,s in old if s['reserved'] and s['before']]),
                  reserved_activity_lost=positions([(r,s) for r,s in old if s['reserved'] and s['before'] and not s['after']]),
                  directly_faulty_activity_lost=positions([(r,s) for r,s in old if s['lost']]),
                  restored_at_direct_fault=sum(r['original_fault'] for r in changes),
                  screen_reasons=Counter(t['reason'] for r in target for t in r['return_trace']['screen']),
                  internal_exact=sum(r['exact_internal'] for r in changes),
                  source_outer_exact=sum(r['exact_outer'] for r in changes),
                  changed_rank=sum(r['rank']!=r['source_rank'] for r in changes),
                  changed_octave=sum(bool(r['octave']) for r in changes),
                  changed_principal_finger=sum(r['previous']!=r['fingers'][0] for r in changes),
                  later_retimed=sum(r['retimed'] for r in changes),
                  later_max_ms=max((r['later_ms'] for r in changes),default=0),
                  later_finger_changes=sum(r['later_fingers'] for r in changes),
                  later_transfer_changes=sum(r['later_transfers'] for r in changes),
                  later_timing_indices=[r['index'] for r in changes if r['retimed']],
                  literal_ms_misses=[r['index'] for r in changes if not r['literal_ms']],
                  literal_ms_extra=sum(r['added'] for r in changes if r['literal_ms']),
                  role=Counter(r['role'] for r in changes),
                  right_before=sum(p['audit']['right'] for p in base),right_after=sum(p['audit']['right'] for p in target))
    assert totals['right_after']-totals['right_before']==totals['extra']
    by_phase={}
    for name in ('return','pre-ending','terminal'):
        group=[(r,s) for r,s in old if s['kind']==name]
        by_phase[name]=dict(**positions(group),reserved=sum(s['reserved'] for r,s in group),
               corrected_activity_lost=sum(s['reserved'] and bool(s['before']) and not s['after'] for r,s in group),
               tried=sum((r['index'],s['slot']) in positions_tried for r,s in group),
               played=sum(r.get('slot')==s['slot'] for r,s in group),
               complete=sum(not s['issues'] for r,s in group))
    by={k:{v:summarize([r for r in records if r[k]==v]) for v in sorted({r[k] for r in records})}
        for k in ('instrument','degree','design')}
    refusal=[dict(index=r['index'],offered=r['offered'],tried=r['attempts'],played=r['played'])
             for r in records if r['attempts']>int(r['played'])]
    incomplete=[dict(index=r['index'],issues={s['slot']:s['issues'] for s in p['audit']['joins'] if s['issues']})
                for r,p in zip(records,target,strict=True) if not r['complete']]
    results=dict(pins=dict(ref,verified=digest(raw),summary=digest(Path(__file__).read_bytes())),
                 overall=totals,by_phase=by_phase,by=by,changed=changes,refused_attempts=refusal,incomplete=incomplete)
    (HERE/'results.json').write_text(json.dumps(results,indent=1,allow_nan=False)+'\n')
    print(json.dumps(dict(overall=totals,by_phase=by_phase),indent=1))


if __name__=='__main__':main()
