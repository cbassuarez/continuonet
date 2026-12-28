"""Check the R167 named attack archive on the two fixed diagnostic seeds.

.venv/bin/python -IB dev/practice/recall_probe167.py
Matched section reads only. The actual continuation and clock are never edited.
"""
import json
from pathlib import Path
import sys
from time import process_time

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import recall_probe as probe
import recall_probe_checks as checks

PIN='d1a9a0eaa674f01e0901f7d091ae92ef658a282429af395d94f7cd4fafbf7f41'
OUT=probe.OUT.with_name('recall_probe167')


def write(path,data):
    with (OUT/path).open('x') as f:
        json.dump(data,f,indent=1,allow_nan=False)
        f.write('\n')


def main():
    assert __debug__
    start=process_time()
    meta,cfg,api=probe.mount('167',PIN)
    from r167 import named167
    names=['Rondeau','Loure','Courante','Gavotta']
    names.extend(n for n,c in cfg[71102].items() if n not in names and c.get('form'))
    assert len(names)==17
    OUT.mkdir(exist_ok=True,parents=True)
    rows=[]
    for name in names:
        for seed in probe.SEEDS:
            study=probe.trial(api,cfg[seed][name],name,named167)
            old=checks.load(f'{name}-{seed}.json')
            study['matchesR165Schedule']=study['hash']==old['hash']
            repeats=[r for r in study['rows'] if 'noContacts' in r]
            assert len(repeats)==2
            for r in repeats:
                prior=next(a for a in old['rows'] if a['label']==r['label'])
                row=checks.describe(study,r)
                row.update(recalledKeys=r['recalledKeys'],noContacts=r['noContacts'],matchesR165Midi=r['hash']==prior['hash'])
                rows.append(row)
            write(f'{name}-{seed}.json',study)
            print(name,seed,round(process_time()-start,2),study['matchesR165Schedule'],
                [(r['label'],r['recalledKeys'],len(r['queries']),r['noContacts']['sameNotes'],
                    r['without']['sameNotes']) for r in repeats],flush=True)
    write('meta.json',dict(meta=meta,names=names,seeds=probe.SEEDS))
    counts={k:sum(r[k] for r in rows) for k in ('sectionRead','passageRead','detailRead',
        'sectionGate','sectionGateDifferent','passageGate','passageWouldBlock','reads','found','mismatch',
        'matchesR165Midi','recalledKeys')}
    for comparison in ['noContacts','without']:
        counts[comparison]={k:sum(r[comparison][k] for r in rows) for k in
             ('sameNotes','sameMidi','sameAttacks','sameClock','sameSeed')}
    print('total',counts,flush=True)
    organ=[]
    for name in names[:4]:
        for seed in probe.SEEDS:
            case=checks.organ(api,cfg[seed][name],name)
            assert 'error' not in case,case
            organ.append(case)
            print('organ',name,seed,[(r['label'],r['added']) for r in case['rows']],flush=True)
    write('summary.json',dict(pin=PIN,counts=counts,rows=rows,organ=organ))


if __name__=='__main__':
    main()
