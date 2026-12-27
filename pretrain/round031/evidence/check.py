"""Sanity checks on the aggregate reports. No holdout labels."""
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
a=json.loads((HERE/'counts.json').read_bytes())
b=json.loads((HERE/'alternatives.json').read_bytes())
assert __debug__
seen=set()
for fold,ledger in a['splits'].items():
    inventory=a['counts'][fold]
    q=inventory['geometry']
    assert q['groups']==sum(len(groups)for groups in ledger.values())
    for source,groups in ledger.items():
        for group in groups:
            assert (source,group) not in seen
            seen.add((source,group))
    if fold not in ('keyboard_train','concert_train'):
        assert all(term not in json.dumps(inventory)for term in ('marked','mordent','discordant','all_signs'))
    assert q.get('half_m',0)==0
    assert sum(q[k+'_editorial']-q[k+'_aligned']for k in ('half','home','local_authentic'))==sum(
        q.get(k,0)for k in ('ambiguous_onset','no_clean_arrival','bass_disagrees'))
    for role in ('early','approach','arrival','next'):
        rows=inventory[role]
        for kind in ('home','half','local_authentic','down_half'):
            assert rows['strict'][kind]['hosts']<=rows['screen'][kind]['hosts']<=rows['all'][kind]['hosts']
        for v in rows.values():
            assert v['same_duration']['groups']<=v['same_file']['groups']
        if role in ('arrival','approach'):
            assert rows['screen']['down_half']['hosts']==0
    assert inventory['arrival']['all']['down_half']['hosts']==q.get('descending_semitone',0)
assert len(seen)==128
assert set(a['splits']['keyboard_train'])=={'scarlatti_sonatas'}
assert len(a['splits']['keyboard_train']['scarlatti_sonatas'])==14
assert all(a['counts']['keyboard_train'][role]['all'][kind]['marked']==0
           for role in ('early','approach','arrival') for kind in ('home','half'))
assert b['pdmx']['strict']['mordents']==4
assert len(b['acord']['selected'])==18
assert all(r['lower']==0 and r['eligible']<=r['anchor']<=r['takes']==35 for r in b['acord']['selected'])
print('Verified work separation, tally balances, held mark masks and placement controls.')
