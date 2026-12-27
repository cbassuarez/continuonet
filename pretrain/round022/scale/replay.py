"""Controlled native inference replay with unchanged source package and weights."""
from hashlib import sha256
import argparse
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT/'local/round022/scale'
CASES = HERE.parent/'cadence/playback.json'
sys.path.insert(0,str(HERE))
from run import encode_int8, infer_int8, digest, save

MODES = ('original','fp32','w8','w8a8')
DEMO = ('major-71102','minor-71102')


def hash_json(obj):
    return sha256(json.dumps(obj,sort_keys=True,allow_nan=False,default=lambda x:x.tolist()).encode()).hexdigest()


def package(root):
    manifest = json.loads((root/'r022/manifest.json').read_text())
    assert manifest['sha256'] == hash_json(manifest['files'])
    assert all(digest(root/n)==h for n,h in manifest['files'].items())
    files = json.loads((HERE.parent/'cadence/package.json').read_text())['files']
    assert all(manifest['files']['r022/cadence/'+n]==h for n,h in files.items())
    return manifest['sha256']


def arrays(policy):
    # Cast the already selected learned policy. Never substitute a scaling run.
    assert policy.weights()['selected']=='adapted'
    theta=[a.astype(np.float32) for a in policy.unpack('adapted')]
    assert sum(v.size for v in theta)==923
    path=OUT/'active-w8.npz'
    np.savez(path,**encode_int8(theta))
    with np.load(path,allow_pickle=False) as f:
        packed={name:f[name] for name in f.files}
    return theta,packed


def arm(case, mode, theta, packed):
    import perform, reader, record, acoustics11, keyaudit
    from r022.cadence import policy, worker
    from r022 import runtime
    distributions=[]
    original=policy.predict
    def infer(rows, method='learned'):
        if method=='clock':
            return original(rows,method)
        assert method=='learned'
        if mode=='original':
            return original(rows)
        x=policy.features(rows).astype(np.float32)
        if mode=='fp32':
            return policy.forward(theta,x)[0]
        return infer_int8(packed,x,mode=='w8a8')

    def used(rows, method):
        # Only worker entry/rank calls, never policy.inspect's descriptive calls.
        output=infer(rows,method)
        distributions.append(dict(inputs=rows, probs=output.tolist()))
        return output

    request=dict(mode='cadence',landings=case['marked'])
    job=dict(placement='free',style='unspecified',study='',
             config=dict(case['config'],cadences='mr09',round022=request))
    with patch.object(policy,'predict',infer),patch.object(worker,'predict',used):
        result=runtime.handle(job,perform.respond)
    raw=reader.verified22(result)
    midi=sha256(raw).hexdigest()
    contacts, tempo, ppq=keyaudit.decode(raw)
    assert keyaudit.scan(contacts,tempo,ppq)['passed'] and ppq==960
    assert result['seed']==case['config']['seed']
    trace=result['round022']['details']
    # Match the bridge for these fixtures. None have post-processing for rests or bare bass.
    assert not set(case['config']).intersection({'hands','silent'})
    sec = record.clock(result)[1]
    at = lambda q: sec(round(q*960)/960)
    events=[[n['m'],at(n['on']),at(n['end']),int(u)] for n,u in
            zip(result['actions'],acoustics11.registered(result),strict=True)]
    scheduled=dict(notes=events,bass=[at(b[1]) for b in result['bass']],
                   length=at(result['length']), instrument=result['instrument'])
    if case['tag'] in DEMO:
        save(OUT/f"replay-{case['tag']}-{mode}.json",dict(midi=midi,scheduled=scheduled,
             distributions=distributions,choices=trace['offered']))
    menus=[(o['slot'],o['head'],o['ranks'],o.get('free')) for o in trace['offered']]
    choices=[o['chosen'] for o in trace['offered'] if 'chosen' in o]
    gate=[o['probabilities'] for o in trace['offered'] if 'chosen' in o]
    available=[sorted(set(map(int,o['ranks']))) for o in trace['offered'] if 'chosen' in o]
    return dict(midi=midi, changed=trace['changed'], reference=trace['reference'],
                proposed=trace.get('proposed'), declined=bool(trace['errors']), checks=trace['errors'],
                size=len(events), keys=hash_json(contacts), tempo=hash_json(tempo),
                scheduled=hash_json(scheduled), bass=hash_json(result['bass']),
                menus=hash_json(menus), sampled=choices, gate=gate, distributions=distributions,
                available=available)


def drift(base, alt, summary):
    fields=('midi','changed','reference','proposed','declined','checks','keys','tempo',
            'scheduled','bass','menus','sampled','gate')
    differences=[name for name in fields if base[name]!=alt[name]]
    for name in differences:
        summary['different'][name]+=1
    a,b=base['distributions'],alt['distributions']
    assert len(a)==len(base['gate']) and len(b)==len(alt['gate'])
    common=0
    for j,(x,y) in enumerate(zip(a,b)):
        if x['inputs']!=y['inputs']:
            break
        common+=1
        p,q=np.asarray(x['probs']),np.asarray(y['probs'])
        d=np.abs(p-q)
        summary['rows']+=len(p)
        summary['sum_abs']+=float(d.sum())
        summary['max_abs']=max(summary['max_abs'],float(d.max()))
        summary['argmax_changes']+=int(sum(p.argmax(axis=1)!=q.argmax(axis=1)))
        indices=base['available'][j]
        summary['available_rows']+=len(indices)
        summary['available_argmax_changes']+=int(sum(p[indices].argmax(axis=1)!=q[indices].argmax(axis=1)))
        if base['gate'][j]!=alt['gate'][j]:
            summary['gate_probability_changes']+=1
        if base['sampled'][j]!=alt['sampled'][j]:
            summary['sampled_changes']+=1
    summary['matched_calls']+=common
    summary['unmatched_calls']+=len(a)+len(b)-2*common
    return differences


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('player',type=Path)
    args=parser.parse_args()
    OUT.mkdir(parents=True,exist_ok=True)
    root=args.player.resolve()
    fingerprint=package(root)
    sys.path[:0]=[str(root/'mr06'),str(root)]
    os.chdir(root)
    import perform
    from r022.cadence import policy
    assert Path(policy.__file__).resolve().is_relative_to(root)
    theta,packed=arrays(policy)
    checks=dict(plan=digest(HERE/'REPLAY-PLAN.md'),code=digest(HERE/'replay.py'),
                quantizer=digest(HERE/'run.py'),package=fingerprint,bank=digest(CASES),
                weights=digest(root/'r022/cadence/weights.json'),numpy=np.__version__,
                parameters=sum(a.size for a in theta),
                packed_bytes=sum(x.nbytes for x in packed.values()),
                packed_hash=digest(OUT/'active-w8.npz'), rows=[],comparisons={})
    for m in MODES[1:]:
        checks['comparisons'][m]=dict(rows=0,matched_calls=0,unmatched_calls=0,
            sum_abs=0.,max_abs=0.,argmax_changes=0,available_rows=0,available_argmax_changes=0,
            sampled_changes=0,gate_probability_changes=0,
            different={k:0 for k in ('midi','changed','reference','proposed','declined','checks','keys',
                                     'tempo','scheduled','bass','menus','sampled','gate')})
    for case in json.loads(CASES.read_text())['rows']:
        takes={m:arm(case,m,theta,packed) for m in MODES}
        baseline=takes['original']
        assert baseline['midi']==case['results']['learned']['midi']
        diffs={m:drift(baseline,takes[m],checks['comparisons'][m]) for m in MODES[1:]}
        checks['rows'].append(dict(tag=case['tag'],midi=baseline['midi'],events=baseline['size'],
            original_changed=baseline['changed'],declined=baseline['declined'],
            calls=len(baseline['distributions']),differences=diffs,
            actual={m:v['midi'] for m,v in takes.items() if v['midi']!=baseline['midi']}))
    for c in checks['comparisons'].values():
        c['mean_abs']=c.pop('sum_abs')/(c['rows']*3)
    checks['accepted_controls']=sum(r['original_changed'] for r in checks['rows'] if r['tag'] in DEMO)
    checks['same_playback']=all(not any(c['different'][k] for k in ('midi','keys','scheduled','tempo','bass'))
                                for c in checks['comparisons'].values())
    assert package(root)==fingerprint
    save(HERE/'replay.json',checks)
    print(checks['comparisons'])
    assert checks['accepted_controls']==2 and checks['same_playback']


if __name__=='__main__':
    main()
