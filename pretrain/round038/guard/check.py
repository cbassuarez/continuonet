"""Read independently captured records, using the R036 verifier process only."""
from collections import Counter
from pathlib import Path
import json, sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import panel


def batch(player,spec):
    name=panel.OUT/player.name
    index=panel.read(name/'index.gz')
    assert panel.sha(panel.encode(spec))==index['spec']
    assert panel.sha(player.with_suffix('.zip').read_bytes())==index['pin']['zip']
    def fetch(job,slot):
        fn=job['name']+'.'+str(slot)+'.gz'
        assert panel.sha((name/fn).read_bytes())==index['records'].pop(fn)
        return panel.read(name/fn)
    return index,fetch


def count(rows):
    used=[r for r in rows if r['status']=='played']
    available=[r for r in rows if r.get('strict37')]
    lost=[r for r in available if r['status']!='played']
    return dict(requests=len({r['name'] for r in rows}),sites=len(rows),
        status=Counter(r['status'] for r in rows),declines=Counter(r.get('reason','') for r in rows
            if r['status']=='declined'),available37=len(available),lost=len(lost),
        lost_reasons=Counter(r.get('reason','') for r in lost),
        hosts=Counter(r.get('role') for r in used),directions=Counter(r.get('sign') for r in used),
        requests_played=len({r['name'] for r in used}))


def compare(player):
    specs=panel.sources()
    base,source=batch(panel.R36,specs)
    trial,candidate=batch(player,specs)
    assert panel.enter(panel.R36)==base['pin']
    import guard
    rows=[]
    for job in specs:
        prior=source(job,None)
        b=prior['piece']
        data=bytes.fromhex(prior['midi'])
        guard.physical(b,data)
        probes=job['tests'][:]
        if job['name']=='fresh-25':
            probes.append(dict(group='after requests',slot=None))
        for test in probes:
            slot=test['slot']
            raw=candidate(job,slot)
            row=dict(name=job['name'],group=test['group'],slot=slot,source=panel.sha(data),
                     instrument=b['instrument'])
            if 'options' in test:
                row.update(strict37=len(test['options']),prior=test['prior'])
            rows.append(row)
            try:
                if 'error' in raw:
                    raise guard.Invalid(str(raw)[:180])
                p=raw['piece']
                midi=bytes.fromhex(raw['midi'])
                trace=p['round024'].get('answer38',{})
                if slot is None:
                    guard.need(not trace,'leaked request')
                row.update(midi=panel.sha(midi),reported=trace.get('status'))
                if slot is not None:
                    guard.need(trace.get('requested')==slot and trace.get('reference')==row['source'],'request identity')
                    guard.need(trace.get('sha256')==row['midi'],'trace digest')
                    row['guards']=len(trace.get('attempts',[]))
                    if row['reported']=='declined':
                        reasons=[x.get('reason','unrecorded') for k in ('attempts','screen') for x in trace.get(k,[])]
                        row['reason']=' / '.join(sorted(set(reasons))) or 'unrecorded'

                verdict=guard.check(b,data,p,midi,test)
                if verdict['status']=='played':
                    route=trace['route']
                    guard.need(trace['slot']==slot and route['role']==verdict['role']
                        and route['direction']==verdict['sign'] and route['notes']==verdict['notes']
                        and route['fingers']==verdict['fingers']+verdict['fingers'][:1],'route record')
                row.update(verdict)
            except (ValueError,AssertionError,KeyError,IndexError,TypeError) as exc:
                import traceback
                last=traceback.extract_tb(exc.__traceback__)[-1]
                row.update(status='error',reason=f'{Path(last.filename).name} {last.lineno} {type(exc).__name__} {str(exc)[:140]}')
                print(row['name'],slot,row['reason'],flush=True)
    assert not base['records'] and not trial['records']
    ordinary=[r for r in rows if r['group']=='panel']
    assert len(rows)==95 and len(ordinary)==76
    summary={group:count([r for r in rows if r['group']==group]) for group in ('panel','Cm','protected','after requests')}
    summary['split']={part:count([r for r in ordinary if r['name'].startswith(part)]) for part in ('exposed','fresh')}
    summary['previously_active']=count([r for r in ordinary if r['prior']])
    summary['previously_plain']=count([r for r in ordinary if not r['prior']])
    summary['adversarial']=json.loads((panel.HERE/'negative.json').read_bytes())
    files={f.name:panel.sha(f.read_bytes()) for f in panel.HERE.iterdir() if f.suffix in ('.py',) or f.name=='PLAN.md'}
    assert summary['adversarial']['tested']==files['guard.py']
    out=dict(reference=base['pin'],candidate=trial['pin'],sources=base['spec'],files=files,
             tests=len(rows),errors=sum(r['status']=='error' for r in rows),summary=summary,
             rows=panel.sha(panel.encode(rows)))
    (panel.OUT/player.name/'report.json').write_text(json.dumps(dict(out,rows=rows),indent=1)+'\n')
    print('76',summary['panel'])
    print('C minor',summary['Cm'])
    print('protected',summary['protected'])
    assert out['errors']==0,out['errors']
    (panel.HERE/'results.json').write_text(json.dumps(out,indent=1)+'\n')


if __name__=='__main__':
    compare(Path(sys.argv[1]).resolve())
