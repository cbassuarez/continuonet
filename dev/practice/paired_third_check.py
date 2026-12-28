"""Matched physical and acoustic checks on the optional paired return."""
from collections import Counter
from contextlib import nullcontext
from hashlib import sha256
from pathlib import Path
import json
import os
import sys
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from paired_third_cases import inputs
from resound_cases import capture, digest, save, PIN, REQUIRED

OUT=HERE.parents[1]/'local/instrument_practice/paired_third'
PANEL='ed5e17d5caae47b73abbb6e682c72ec18391e680789ff959a0143a723d22ff72'
ARMS=('off','room','pair')


def issue(prefix):
    assert sha256((OUT/'requests.json').read_bytes()).hexdigest()==PANEL
    for k,v in dict(REQUIRED,RESOUND=1,FORECAST=1,PAIRED_THIRD=1).items():
        os.environ['CONTINUONET_'+k]=str(v)
    import preview,form_test
    files,info=preview.snapshot()
    assert info['checkpoint']==PIN and len(prefix)>=12 and info['session'].startswith(prefix)
    ident=info['session'][:12]
    with patch.object(preview,'snapshot',return_value=(files,info)):
        api=form_test.bridge()
    assert api['resound'].METHOD=='pair'
    dest=OUT/ident
    dest.mkdir(exist_ok=True)
    tests=inputs()
    for method in ARMS:
        target=dest/(method+'.json')
        if target.exists():
            old=json.loads(target.read_bytes())
            assert old['session']==info['session'] and old['panel']==PANEL and old['method']==method
            continue
        rows=[]
        for j,test in enumerate(tests,1):
            row=capture(api,test,method)
            rows.append(row)
            if j%70==0:print(method,j,'changed',sum(any(e['status']=='issued' for e in r['events']) for r in rows),flush=True)
        save(target,dict(method=method,session=info['session'],panel=PANEL,
                         resources=digest({k:sha256(v).hexdigest() for k,v in files.items()}),rows=rows))
        print(method,Counter(q.get('error','issued') for q in rows),flush=True)


if __name__=='__main__':
    issue(sys.argv[1])
