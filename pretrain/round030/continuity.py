"""Replay every fixed R029 chain through the new entry point."""
from collections import Counter
from pathlib import Path
from hashlib import sha256
import json,sys,os
HERE=Path(__file__).resolve().parent
A=HERE.parent/'round029'
player=Path(sys.argv[1]).resolve()
os.chdir(player)
sys.path[:0]=[str(player),str(A)]
import reader
from timeline29 import append,test
from r024.ledger24 import fingerprint
from r030.measured30 import checked
read=lambda f:json.loads((A/(f+'.json')).read_bytes())
assert reader.chains is reader.round030 is reader.round029
result=dict(archive=sha256(player.with_suffix('.zip').read_bytes()).hexdigest(),panels={})
for src,report in (('frozen','chains'),('confirm','confirm-results'),('verify','verify-results')):
    totals=Counter()
    for case,ref in zip(read(src)['cases'],read(report)['rows'],strict=True):
        past=seq=None
        for n,(opts,record) in enumerate(zip(case['jobs'],ref['planned'],strict=True)):
            try:
                p=reader.chains(**opts,continuation=dict(keep=case['width'] if n<2 else None,after=past))
            except reader.NoReading as err:
                assert 'rejected' in record and str(err)[:480]==record['rejected']
                totals['declined']+=1
                break
            r=p['round024']['join29']
            assert r['source']==record['sha']==sha256(reader.verified30(p)).hexdigest()
            assert r['mode']==record['mode'] and r['pause_ms']==record['ms']
            assert r.get('support')==([tuple(x) for x in record['support']] if record['support'] else None)
            assert r['resolved']==record['resolved']
            past=r['after']
            assert past['digest']==fingerprint(past['body'])
            history=checked(past['body'])
            assert len(history)==min(16,case['width']*(n+1)+int(n==2))
            seq=append(seq,past['body']['physical'],r['pause_ms'])
            assert test(seq) and fingerprint(seq)==record['complete_hash']
            totals.update(jobs=1,joins=int(n>0),promises=len(r['resolved']),history=len(history),complete=int(n==2))
    result['panels'][src]=totals
    print(src,totals,flush=True)
(HERE/'continuity.json').write_text(json.dumps(result,indent=1)+'\n')
