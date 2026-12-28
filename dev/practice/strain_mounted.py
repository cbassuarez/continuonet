"""Verify the complete opt-in mount against both isolated trials and the pedal controls."""
from pathlib import Path
from unittest.mock import patch
import json
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import preview
from form_test import bridge
from strain_windows import OUT, SEEDS, digest, issue, presets


def dances(api,files,info):
    study=json.loads((OUT/'trial.json').read_bytes())
    assert digest(files['practice/strain_placement.py'])==study['policy']
    cases={seed:presets(api,files,seed) for seed in SEEDS}
    checks=[]
    for row in study['results']:
        seed,name=row['seed'],row['name']
        score=cases[seed][name]
        got=issue(api,name,score,info)
        assert got['wireSHA256']==row['new']
        assert json.loads(json.dumps(got['sections']))==row['reading']['sections']
        changed=row['old']!=row['new']
        if changed:
            # Even an apparently playable contact must be withdrawn as a
            # complete reading if the final witness refuses it.
            policy=api['strain_placement']
            with patch.object(policy,'verify',side_effect=policy.Decline('withhold')) as refuse:
                restored=issue(api,name,score,info)
            assert refuse.called and restored['wireSHA256']==row['old']
            original=json.loads((OUT/f'{name}-{seed}.json').read_bytes())
            assert json.loads(json.dumps(restored['sections']))==original['sections']
        checks.append(dict(seed=seed,name=name,contacts=got['contacts'],changed=changed,
                           sha256=got['wireSHA256'],withdrawn=changed))
        print(name,seed,got['contacts'],changed,flush=True)
    assert len(checks)==8
    return checks


def controls(api):
    root=OUT.parents[1]/'handoff/listen/8855'
    checks=[]
    for label in ('pedal-0','pedal-25','pedal-50','pedal-75','pedal-100','bb-50','bb-100'):
        data=json.loads((root/(label+'.json')).read_bytes())
        reading=json.loads(api['realize'](json.dumps(data['config'])))
        assert 'error' not in reading,reading.get('error')
        same=all(reading[k]==data['bridge'][k] for k in ('seed','bass','length','notes','sha256'))
        print(label,'same' if same else 'changed',flush=True)
        checks.append(dict(label=label,sha256=reading['sha256'],same=same))
    return checks


if __name__=='__main__':
    assert __debug__ and preview.STRAIN_PLACEMENT and preview.BOW_BARS and preview.SUSTAIN
    files,info=preview.snapshot()
    print(info['session'],flush=True)
    with patch.object(preview,'snapshot',return_value=(files,info)):
        api=bridge()
    dest=OUT.parent/info['session'][:12]
    dest.mkdir(exist_ok=True)
    results=dict(session=info['session'],control=controls(api),forms=dances(api,files,info))
    (dest/'issued.json').write_text(json.dumps(results,indent=2)+'\n')
