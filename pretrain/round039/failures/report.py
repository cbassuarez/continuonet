"""Reduce the native diagnostic traces without replaying or selecting a reading."""
from collections import Counter
from pathlib import Path
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import trace39 as t


def main():
    records=[]
    attempts=[]
    proofs=[]
    reserves=[]
    sites=[]
    detail=[]
    for cfg,source in t.jobs():
        i=source['index']
        d=json.loads((t.OUT/f'{i}.json').read_bytes())
        assert d['original_midi']==d['midi']==source['midi']
        assert d['base']==d['observed']
        assert all(bool(r['errors'])==bool(r['detected']) for r in d['base'])
        offers=d['attempts']
        sites.extend(d['base'])
        attempts.extend(offers)
        proofs.extend(d['proofs'])
        reserves.extend(v for a in offers for r in a['renders'] for v in r['reservations'])
        assert len(d['proofs'])==2*len(offers) and offers[0]['muted']==source['omit']
        assert all(not j['errors'] and not j['detected'] for a in offers for j in a['joins'])
        assert all(a['bound']['kind']==offers[0]['bound']['kind'] for a in offers)
        first=offers[0]['bound']
        best=first['tries'][-1]
        assert all(a['bound']['tries'][-1].get('passed')==best.get('passed') and
                   a['bound']['tries'][-1]['slot']==best['slot'] for a in offers)
        if first['kind']=='lengthened':
            assert first['literal_root'] and first['still_down']
        changes=first['changes'][0]
        rec=dict(index=i,failed=[r['slot'] for r in d['base'] if r['errors']],proposals=len(offers),
                 first_divergence=changes,kind=first['kind'],approach=first['approach'],
                 offline_slot=best['slot'] if best.get('passed') else None,
                 cross_statement=best['cycle']!=first['original_cycle'] if best.get('passed') else None)
        if 'release_ms' in first:
            rec['release_delta_ms']=first['release_ms']
        records.append(rec)
        detail.append(d)
    assert all(r['failed']=='Earlier action or left hand' and r['clock'] for r in proofs)
    assert all(r['wanted']==r['grip'] for r in reserves)
    assert len(proofs)==72
    octave=json.loads((t.OUT/'octave.json').read_bytes())
    out=dict(player=t.PLAYER.name,files={p.name:t.sha(p.read_bytes()) for p in t.HERE.glob('*.py')},
        trace=t.sha(t.encoded(detail)),sources=len(records),joins=len(sites),
        faulty=sum(bool(r['errors']) for r in sites),faults=Counter(k for r in sites for k in r['errors']),
        proposals=len(attempts),unique_midi=len({a['midi'] for a in attempts}),reservations=len(reserves),
        refusals=Counter(r['failed'] for r in proofs),first_difference=Counter(r['kind'] for r in records),
        same_statement=sum(r['cross_statement'] is False for r in records),
        offline_sources=sum(r['offline_slot'] is not None for r in records),
        offline_proposals=sum(bool(a['bound']['tries'][-1].get('passed')) for a in attempts),
        extra_octave=[r['info'] for r in octave['offers']],octave_contact_only=octave['mechanical'],cases=records)
    (t.HERE/'results.json').write_text(json.dumps(out,indent=1)+'\n')
    print({k:v for k,v in out.items() if isinstance(v,int)})


if __name__=='__main__':
    main()
