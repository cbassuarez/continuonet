"""Request and written-position denominators, per condition and independent interval design."""
from collections import Counter
import sys
from pathlib import Path
import json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from capture import HERE,LOCAL,digest

def score(rows):
    totals=dict(requests=len(rows),designs=len({r['design'] for r in rows}),written=len(rows)*3)
    for key in ('old','new'):
        readings=[r[key] for r in rows if r[key]['status']=='played']
        slots=[s for x in readings for s in x['joins']]
        totals[key]=dict(played=len(readings),all_correct=sum(r['complete'] for r in readings),
                         native_complete=sum(r['native'] is True for r in readings),
                         correct=sum(not s['issues'] for s in slots),joins=len(slots),
                         faults=Counter(v for s in slots for v in s['issues']),
                         tie_modes=Counter(s['mode'] for s in slots),
                         potential_early_extensions=sum(s['extendable'] for s in slots),
                         failed_with_candidate=sum(s['extendable'] and bool(s['issues']) for s in slots),
                         target_probe=sum(s['target_probe'] for s in slots))
    applicable=[r for r in rows if 'midi_changed' in r]
    changed=[r for r in applicable if r['midi_changed']]
    paired=[(a,b) for r in applicable for a,b in zip(r['old']['joins'],r['new']['joins'],strict=True)]
    plus=[b for a,b in paired if a['issues'] and not b['issues']]
    minus=[b for a,b in paired if b['issues'] and not a['issues']]
    totals.update(changed=len(changed),proofs=sum('proof' in r for r in changed),
                  changed_designs=len({r['design'] for r in changed}),
                  unchanged=sum(not r['midi_changed'] and not r['fingers_changed'] for r in applicable),
                  gained=sum(not r['old']['complete'] and r['new']['complete'] for r in rows),
                  lost=sum(r['old']['complete'] and not r['new']['complete'] for r in rows),
                  improved_by_role=Counter(s['kind'] for s in plus),lost_by_role=Counter(s['kind'] for s in minus),
                  gained_positions=len(plus),lost_positions=len(minus),
                  right_attacks_before=sum(r['old']['right'] for r in changed),
                  right_attacks_after=sum(r['new']['right'] for r in changed),
                  upper_activity_before=sum(r['old']['active'] for r in changed),
                  upper_activity_after=sum(r['new']['active'] for r in changed),
                  additional_omissions=sum(len(r['proof']['added_omissions']) for r in changed if 'proof' in r))
    candidates=[r for r in applicable if not r['old']['complete'] and
                next(z for z in r['old']['joins'] if z['issues'])['extendable']]
    totals.update(initial_fault_open=[r['index'] for r in candidates],
                  left_locked=sum(r['proof']['left'] for r in changed if 'proof' in r),
                  earlier_right_locked=sum(r['proof']['earlier_right'] for r in changed if 'proof' in r),
                  later_new_fingers=sum(r['proof']['changed_fingers'] for r in changed if 'proof' in r))
    for probe in ('target_probe','approach_probe'):
        totals[probe]=dict(gained=sum(not a[probe] and b[probe] for a,b in paired),
                           lost=sum(a[probe] and not b[probe] for a,b in paired))
    return totals


def main():
    raw=(LOCAL/'pairs.json').read_bytes()
    data=json.loads(raw)
    pins=data['pins']
    assert pins['verify']==digest((HERE/'audit39.py').read_bytes())
    rows=data['results']
    assert len(rows)==96
    overall=score(rows)
    groups={}
    for field in ('depth','instrument','degree','design'):
        groups[field]={}
        for v in sorted({r[field] for r in rows}):
            stats=score([r for r in rows if r[field]==v])
            if field!='depth':
                stats={k:stats[k] for k in ('requests','changed','gained','lost','gained_positions','lost_positions')}
            groups[field][v]=stats
    changes=[]
    failures=[]
    errors=[]
    for r in rows:
        if r.get('error'):errors.append(dict(index=r['index'],message=r['error']))
        if r.get('midi_changed'):
            before,after=r['old'],r['new']
            changes.append(dict(index=r['index'],design=r['design'],degree=r['degree'],
                   instrument=r['instrument'],proof=r.get('proof'),old=before['midi'],new=after['midi'],
                   earlier_fingers=before['fingers'],new_fingers=after['fingers'],
                   faults={s['slot']:s['issues'] for s in before['joins'] if s['issues']},
                   right=[before['right'],after['right']],active=[before['active'],after['active']]))
        if not r['new']['complete']:
            failures.append(dict(index=r['index'],old=r['old']['status'],new=r['new']['status'],
                       issues={s['slot']:s['issues'] for s in r['new']['joins'] if s['issues']},
                       attempts=[t['reason'] for t in r.get('remaining',{}).get('failures',[])],
                       reason=r['new'].get('reason')))
    out=dict(pins=dict(pins,pairs=digest(raw),counts=digest(Path(__file__).read_bytes())),overall=overall,
             by=groups,changed=changes,remaining=failures,errors=errors)
    (HERE/'results.json').write_text(json.dumps(out,indent=1,allow_nan=False)+'\n')
    print(json.dumps(overall,indent=1))
    for k,v in groups['depth'].items():
        print(k,v['old']['all_correct'],v['new']['all_correct'],v['old']['correct'],v['new']['correct'])
    print('changed',[r['index'] for r in changes],'errors',[r['index'] for r in errors])
    assert not errors


if __name__=='__main__':main()
