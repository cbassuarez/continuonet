"""Summarize the matched harpsichord readings and isolate any selector effects.

.venv/bin/python -IB dev/practice/recall_probe_checks.py
Run after recall_probe.py. Positive controls cover the same two seeds only.
"""
from collections import Counter, defaultdict
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
import json
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import recall_probe as probe
from recall_probe import OUT, SEEDS, PIN
import numpy as np

CALLERS=('section106.choose','passage113.options','phrase121.earlier')


def load(name):
    return json.loads((OUT/name).read_bytes())


def mask_one(native,cfg,key):
    from r106 import form106
    original=form106.past
    def masked(request):
        which=sys._getframe(1)
        path=which.f_globals['__name__'].split('.')[-1]+'.'+which.f_code.co_name
        return {} if path==key else original(request)
    with patch.object(form106,'past',masked):
        return json.loads(native(deepcopy(cfg),section=True))


def isolate(api,cfg,report):
    # Use the intact performance up to every target, including all joins,
    # then report a local matched re-read only. Never propagate the ablation.
    native=api['_read']
    outcomes=[]
    position=0
    def wrapped(part,section=False):
        nonlocal position
        row=report['rows'][position]
        position+=1
        baseline=json.loads(native(deepcopy(part),section=section))
        assert row['hash']==baseline['sha256']
        if 'without' in row and not row['without']['sameNotes']:
            heard=probe.heard(baseline)['notes']
            results={}
            for key in CALLERS:
                if not row['readers'].get(key):
                    continue
                reply=mask_one(native,part,key)
                comparison=probe.changes(baseline,reply)
                if 'error' not in comparison and not comparison['sameNotes']:
                    old,new=[Counter((n[0],n[1]) for n in notes) for notes in
                             (heard,probe.heard(reply)['notes'])]
                    comparison['addedByHistory']=list((old-new).elements())
                    comparison['removedByHistory']=list((new-old).elements())
                results[key]=comparison
            outcomes.append(dict(name=report['name'],seed=report['seed'],returnName=row['label'],
                                 contacts=len(heard),without=row['without'],effects=results))
        return json.dumps(baseline)
    with patch.dict(api,{'_read':wrapped}):
        issued=json.loads(api['realize'](json.dumps(cfg)))
    assert issued['sha256']==report['hash']
    return outcomes


def describe(case,row):
    roll,passage,earlier=[bool(row['readers'].get(k)) for k in CALLERS]
    amount=case['level']
    past=row['history']
    u=float(np.random.default_rng([row['seed'],540054]).random())
    chance=.025 if past[-1][0] else .12 if any(x[0] for x in past[-3:]) else .29
    direct=roll and u<chance*amount
    neutral=roll and u<.18*amount
    invited=passage and .40<=u<.40+.29*amount
    return dict(name=case['name'],seed=case['seed'],sectionSeed=row['seed'],label=row['label'],level=amount,
                draw=u,history=past,sectionRead=roll,passageRead=passage,detailRead=earlier,
                sectionThreshold=chance*amount,neutralThreshold=.18*amount,
                sectionGate=direct,sectionGateDifferent=direct!=neutral,passageGate=invited,
                passageWouldBlock=invited and past[-1][2]>=330 and u>.47,
                reads=len(row['queries']),found=sum(bool(q['actual']) for q in row['queries']),
                mismatch=sum(q['actual']!=q['named'] for q in row['queries']),
                without=row['without'])


def organ(api,cfg,name):
    # Registration uses the completed physical hand and the named prior summary.
    original=api['organ_return'].register
    rows=[]
    def listen(notes,join,prior,origin,protected=False):
        before=deepcopy(notes)
        effect=original(notes,join,prior,origin,protected=protected)
        assert [r[:3] for r in notes]==[r[:3] for r in before]
        added=sum(a[3]!=b[3] for a,b in zip(before,notes,strict=True))
        assert added==(effect or {}).get('added',0)
        rows.append(dict(added=added,detail=effect))
        return effect
    with patch.object(api['organ_return'],'register',listen):
        r=json.loads(api['realize'](json.dumps(dict(cfg,instrument='organ'))))
    if 'error' in r:return dict(name=name,seed=cfg['seed'],error=r['error'])
    seen=defaultdict(list)
    for s,change in zip(r['trace']['sections'],rows,strict=True):
        label=s['label']
        change['label']=label+str(len(seen[label])+1)
        if seen[label]:
            assert change['detail']['previous']==seen[label][-1]
        seen[label].append(s['played'])
    return dict(name=name,seed=cfg['seed'],hash=r['sha256'],rows=rows)


def main():
    meta=load('meta.json')
    assert meta['meta']['checkpoint']==PIN
    _,cfg,api=probe.mount()
    allrows=[]
    isolated=[]
    for name in meta['names']:
        for seed in SEEDS:
            study=load(f'{name}-{seed}.json')
            rows=[describe(study,r) for r in study['rows'] if 'without' in r]
            assert len(rows)==2
            allrows.extend(rows)
            if any(not r['without']['sameNotes'] for r in rows):
                isolated.extend(isolate(api,cfg[seed][name],study))
    counts={key:sum(r[key] for r in allrows) for key in ('sectionRead','passageRead','detailRead','sectionGate',
                     'sectionGateDifferent','passageGate','passageWouldBlock','reads','found','mismatch')}
    counts['sameNotes']=sum(r['without']['sameNotes'] for r in allrows)
    counts['sameMidi']=sum(r['without']['sameMidi'] for r in allrows)
    counts['sameClock']=sum(r['without']['sameClock'] for r in allrows)
    counts['sameSeed']=sum(r['without']['sameSeed'] for r in allrows)
    print('all',counts,flush=True)
    for r in isolated:print('effect',r['name'],r['seed'],r['returnName'],
                          [k for k,v in r['effects'].items() if not v.get('sameNotes')],flush=True)
    for r in allrows:
        if r['name']=='Rondeau':print('rondeau',r,flush=True)
    org=[organ(api,cfg[s][n],n) for n in meta['names'][:4] for s in SEEDS]
    for r in org:
        print('organ',r['name'],r['seed'],r.get('error') or [(q['label'],q['added']) for q in r['rows']],flush=True)
    report=dict(pin=PIN,counts=counts,rows=allrows,effects=isolated,organ=org)
    (OUT/'summary.json').write_text(json.dumps(report,indent=1,allow_nan=False)+'\n')


if __name__=='__main__':main()
