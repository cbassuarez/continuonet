"""Separate the effect of the new dry estimate and rejoining a pair.

Each arm uses the unchanged reader at the identical seed. This diagnostic
does not write models or alter any of the served trials.
"""
from pathlib import Path
from unittest.mock import patch
import json
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import preview,form_test
import balance_compare as measurements
import passage_audit
import balance_panel as panel
from balance_issued import CONTROL,BASE

FIRST='0a1a9fce3b81'


def run():
    assert __debug__ and preview.PAIRED
    files,info=preview.snapshot()
    with patch.object(preview,'snapshot',return_value=(files,info)):
        api=form_test.bridge()
    dest=BASE/info['session'][:12]
    dest.mkdir(exist_ok=True)
    module=api['paired_balance']
    ordinary=api['inner_balance'].saved
    _,start=measurements.panel(CONTROL)
    _,single=measurements.panel(FIRST)
    _,both=measurements.panel(info['session'])
    env,_=measurements.mapped()
    summary={}
    rows=[]
    tests=[r for r in panel.exercises() if r['group'] not in measurements.PROTECTED]
    for test in tests:
        name=test['name']
        initial=start[name]
        versions={'single':single[name], 'both':both[name]}
        with patch.object(module,'paired',return_value=()):
            versions['estimate']=panel.capture(api,test)
        with patch.object(module,'estimate',ordinary):
            versions['pair']=panel.capture(api,test)
        for arm,trial in versions.items():
            trial=json.loads(json.dumps(trial,allow_nan=False))
            problems,changes=measurements.violations(initial,dict(trial,pairedTrial=arm in ('both','pair')))
            assert not problems,(name,arm,problems)
            rows.append(dict(name=name,group=test['group'],arm=arm,begin=initial['begin'],end=initial['end'],
                 changed=initial['sha256']!=trial['sha256'],splits=changes,
                 timings=measurements.timings(initial,trial,env),midi=trial['sha256']))
    for group in ('all','isolated','repeated','non-tonic'):
        summary[group]={}
        for arm in ('single','pair','estimate','both'):
            data=[r for r in rows if r['arm']==arm and (group=='all' or r['group']==group)]
            stats=measurements.summarize(data)
            summary[group][arm]=stats
            print(group,arm,stats['locations'], {k:v['net'] for k,v in stats['margins'][12].items()},flush=True)
    (dest/'factors.json').write_text(json.dumps(dict(session=info['session'],groups=summary,rows=rows),
                                                allow_nan=False)+chr(10))


if __name__=='__main__':run()
