"""Compare all issued requests against the reported R052 ordinary readings."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from run import D,check,P,PIN
from collections import Counter
import json
source=D.parent/'cadence/results.json'
target=D/'results.json'
a,b=map(check.read,(source,target))
assert b['archive']==PIN
totals=Counter()
changes=[]
for name,rec in b['records'].items():
    before=a['records'][name]
    assert rec['config']==before['config']
    for key in ('ordinary','comparison'):
        if key in rec:
            totals[key]+=1
            assert rec[key]==before[key],(name,key)
    for x,y in zip(before['answers'],rec['answers'],strict=True):
        assert x['slot']==y['slot']
        old=x['base_matches']
        cmp=y['diff']
        totals['answers']+=1
        assert y['base_matches'] and not y['errors'] and not cmp['outside'] and cmp['same_clock'] and cmp['same_left'] and cmp['same_register'],(name,y)
        if y['status']=='declined':
            assert y['same_as_ordinary'] and not cmp['removed'] and not cmp['added']
        else:
            assert y['status']=='played' and cmp['exact'] and cmp['added']==3 and cmp['removed']==1
        totals[y['status']]+=1
        if old:
            assert x['midi']==y['midi'] and x['status']==y['status']
            totals['same_untouched']+=1
        else:
            changes.append(dict(case=name,slot=y['slot'],before=x['status'],after=y['status'],former_outside=x['diff']['outside'],identical=x['midi']==y['midi']))
            totals['reanchored']+=1
assert len(changes)==12 and totals['answers']==34
log=dict(previous=check.sha(source.read_bytes()),now=check.sha(target.read_bytes()),counts=totals,changes=changes)
(D/'changes.json').write_text(json.dumps(log,indent=1)+'\n')
print(totals)
