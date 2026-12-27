"""Summarize the replay without exposing any notes in the project report."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
LOCAL=HERE.parents[2]/'local/round038/restore'


def count(rows):
    chosen=[r for r in rows if r['played'] is not None]
    all_slots=[(r,s) for r in rows for s in r['slots']]
    def size(pairs):
        return dict(slots=len(pairs),requests=len({r['index'] for r,s in pairs}),
                    shapes=len({r['design'] for r,s in pairs}))
    fault=[(r,s) for r,s in all_slots if s['faults']]
    activity=[(r,s) for r,s in fault if s['prior']]
    tagged=[(r,s) for r,s in all_slots if s['tag']]
    lost=[(r,s) for r,s in tagged if not s['plain']]
    viable=[(r,s) for r,s in tagged if s['viable']]
    played=[(r,s) for r,s in all_slots if s['slot']==r['played']]
    assert len(played)==len(chosen) and all(r['ordinary']!=r['midi'] for r in chosen)
    assert all(r['ordinary']==r['midi'] for r in rows if r not in chosen)
    assert all(r['wanted']==[s['slot'] for s in r['slots'] if s['tag'] and s['viable']] for r in rows)
    assert all((r['wanted'] or [None])[0]==r['played'] for r in rows)
    def kinds(pool):
        return Counter('/'.join(sorted({n[3] for n in s['prior']})) for r,s in pool)
    def disposition(r):
        if r['played'] is not None:return 'played'
        if any(s['tag'] for s in r['slots']):return 'no_legal_tag'
        if any(s['prior'] and s['faults'] for s in r['slots']):return 'unreserved_activity'
        if any(s['faults'] for s in r['slots']):return 'no_fault_activity'
        return 'no_fault'
    return dict(all=size(all_slots),ordinary_clean=sum(r['clean'] for r in rows),
        ordinary_failures=size([(r,s) for r,s in all_slots if s['errors']]),
        ordinary_active=size([(r,s) for r,s in all_slots if s['plain']]),
        repaired=sum(r['repair'] for r in rows),fault=size(fault),activity_on_fault=size(activity),
        marked=size(tagged),marked_lost_activity=size(lost),
        marked_with_activity_remaining=size([(r,s) for r,s in tagged if s['plain']]),
        legal=size([(r,s) for r,s in all_slots if s['viable']]),
        legal_marked=size(viable),played=size(played),
        disposition=Counter(disposition(r) for r in rows),
        marked_ineligible=Counter(s['screen'] or 'no adjacent route' for r,s in tagged if not s['viable']),
        marked_before=kinds(tagged),played_before=kinds(played),
        picked_later_marked=sum(next(s['slot'] for s in r['slots'] if s['tag'])!=r['played'] for r in chosen),
        multiple_viable_marked=sum(len(r['wanted'])>1 for r in chosen),
        calls=sum(len(r['calls']) for r in rows),
        untouched_requests=len(rows)-len(chosen),untouched_slots=len(all_slots)-len(chosen),
        same_keys=sum(r['same_keys'] for r in chosen),same_notes=sum(r['same_notes'] for r in chosen),
        played_route=Counter(str(r['route']) for r in chosen),
        played_clause=Counter(s['clause'] for r,s in played),
        played_voice=Counter(r['voice'] for r in chosen),
        played_indices=[r['index'] for r in chosen])


def main():
    name=Path(sys.argv[1]).name if len(sys.argv)>1 else 'player-16c2763d2d43'
    path=LOCAL/(name+'.json')
    content=path.read_bytes()
    report=json.loads(content)
    rows=report['results']
    assert len(rows)==96 and all('error' not in r for r in rows)
    assert report['pins']['checks']==sha256((HERE/'replay.py').read_bytes()).hexdigest()
    source=LOCAL.parent/'transfer/observations.json'
    assert sha256(source.read_bytes()).hexdigest()==report['pins']['local/round038/transfer/observations.json']
    previous=json.loads(source.read_bytes())['results']
    marked=[]
    for r,b in zip(rows,previous,strict=True):
        assert r['index']==b['index']
        for s,old in zip(r['slots'],b['slots'],strict=True):
            assert s['slot']==old['slot']
            if not s['tag']:continue
            assert s['prior'][0][0]>=old['arrival']
            marked.append(dict(index=r['index'],slot=s['slot'],earlier=len(s['prior']),
                               reserved=len(s['plain']),same=s['plain']==s['prior'],screen=s['screen']))
    groups={}
    for key in ('degree','instrument'):
        groups[key]={}
        for value in sorted({r[key] for r in rows}):
            group=count([r for r in rows if r[key]==value])
            groups[key][value]={k:group[k] for k in ('all','marked','legal_marked','played','disposition')}
    summary=count(rows)
    assert summary['all']['slots']==240
    summary.update(marked_survivors=[r for r in marked if r['reserved']],
                   later_marked_indices=[r['index'] for r in rows if r['played'] and
                       next(s['slot'] for s in r['slots'] if s['tag'])<r['played']],
                   matching_key_indices=[r['index'] for r in rows if r.get('same_keys')],
                   earlier_nonbasic_contacts=sum(len(s['prior']) for r in rows
                       for s in r['slots'] if s['slot']==r['played']))
    doc=dict(player=name,pins=dict(report['pins'],counts=sha256(Path(__file__).read_bytes()).hexdigest(),
             replay=sha256(content).hexdigest()),summary=summary,groups=groups)
    (HERE/(name+'.json')).write_text(json.dumps(doc,indent=1)+'\n')
    print(json.dumps(summary,indent=1))
    for key,values in groups.items():
        for value,v in values.items():print(value,v['played'],v['disposition'])


if __name__=='__main__':main()
