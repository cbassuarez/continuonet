"""Reject any change to a successful prior approach, including held fingers and order."""
from pathlib import Path
import json,sys
from collections import Counter
from hashlib import sha256
HERE=Path(__file__).resolve().parent; ROOT=HERE.parents[1]
def audit(ver):
    def data(v):
        d=ROOT/'pretrain'/('round'+v)
        raw=(ROOT/'local'/d.name/'regression.jsonl').read_bytes()
        rows=list(map(json.loads,raw.splitlines()))
        result=json.loads((d/'regression.json').read_bytes())
        assert len(result['jobs'])==len(rows)==400
        for score,q in zip(result['jobs'],rows,strict=True):
            assert score['midi']==q['midi']and not q['bad']
        return rows,sha256(raw).hexdigest()
    baseline,prior=data('075')
    current,after=data(ver)
    counts=Counter()
    earlier=[]
    def before(r):
        return [x for x in r['hands']if x['tick']<r['start']or x['track']!=2]
    def approach(r):
        return [x for x in r['acts']if x['on']*960<r['start']-.01 or x['hand']=='L']
    for i,(a,b) in enumerate(zip(baseline,current,strict=True)):
        counts['total']+=1
        assert all(a[k]==b[k]for k in ('written','start','bass','tempo','grip','b','mpb'))
        assert set(a['holds'])<=set(b['holds']) and all(x in b['marks']for x in a['marks'])
        counts['anticipations']+=a['flight']
        counts['retained']+=len(b['holds'])
        counts['directions']+=len(b['marks'])
        assert bool(a['bind'])==bool(b['bind'])
        if a['flight']!=b['flight']or before(a)!=before(b) or approach(a)!=approach(b):
            earlier.append(i)
            continue
        if a['midi']==b['midi']:
            assert a['hands']==b['hands'] and a['acts']==b['acts']
            counts['same']+=1
            continue
        e=b['trace']['ending']
        assert not a['end']and b['end']and e['fifth']['pc']==b['b']%12 and e['ring_ms']>=150
        assert b['trace']['status']=='played'and not b['trace']['explicit']
        assert len(a['hands'])+e['added']==len(b['hands'])
        counts[e['mode']]+=1
    if ver=='078':assert len(earlier)==33
    else:assert not earlier,earlier
    return dict(sha256=after,reference=prior,total=counts,displaced=earlier)
if __name__=='__main__':
    for v in sys.argv[1:]:
        r=audit(v)
        (HERE.parent/('round'+v)/'preserve.json').write_text(json.dumps(r,indent=1)+'\n')
        print(v,r['total'],len(r['displaced']))
