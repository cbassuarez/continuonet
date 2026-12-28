"""Exercise the literal five-D input under the pinned R167 keyboard bridge.

Run .venv/bin/python -IB dev/practice/portable_pedal.py before the browser.
The issued notes are a diagnostic. No fitted parameters use these cases.
"""
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','VECLIB_MAXIMUM_THREADS','MKL_NUM_THREADS'):
    os.environ[key]='1'

HERE=Path(__file__).resolve().parent
LOCAL=HERE.parents[1]/'local/instrument_practice'
OUT=LOCAL/'portable/pedal167'
REFERENCE=LOCAL/'balance/register/65445'
SESSION='497ca4ceeb5e25035499ed137ca19f4841f78e30bfbcb078b739e6545d48fbdf'
PIN='d1a9a0eaa674f01e0901f7d091ae92ef658a282429af395d94f7cd4fafbf7f41'
OLD='cb08837e124bfde714e2703d7422f4b8a7ac2d70b97af2791d88fa4a52b68624'
LEVELS=(0,25,50,75,100)
sys.path.insert(0,str(HERE))


def save(name, data):
    OUT.mkdir(parents=True,exist_ok=True)
    path=OUT/name
    payload=json.dumps(data,allow_nan=False,indent=1)+'\n'
    if path.exists():
        assert path.read_text()==payload, name
    else:
        with path.open('x') as stream:
            stream.write(payload)
    return sha256(path.read_bytes()).hexdigest()


def native():
    from portable_check import build
    player,files,raw,meta=build('167')
    assert meta['checkpoint']==PIN and meta['session']==SESSION
    assert raw['bridge.py']==files['bridge.py']
    names=('audio.js','instrument.json','samples/room.flac','bridge.py','script.js',
           'worker.js','players.js','presets.js','music.js','take.js')
    manifest={k:sha256(files[k]).hexdigest() for k in names}
    api={}
    sys.path.insert(0,str(player))
    os.chdir(player)
    exec(compile(raw['bridge.py'],'bridge.py','exec'),api)
    assert Path(api['reader'].__file__).parent==player
    readings={}
    for amount in LEVELS:
        label=f'pedal-{amount}'
        reference=json.loads((REFERENCE/f'{label}.json').read_bytes())
        assert reference['session']==OLD
        cfg=reference['config']
        assert cfg['seed']==71111 and cfg['florid']==amount/100
        assert cfg['text'].startswith('D3*4 | '*5+'C3*2 ') and cfg['bpm']==58
        result=json.loads(api['realize'](json.dumps(cfg)))
        assert 'error' not in result and result['seed']==71111, result.get('error')
        cut=result['bass'][5]
        opening=sorted((x for x in result['notes'] if x[1]<cut),key=lambda n:n[1])
        assert len(result['bass'])==len(reference['bass'])
        for onset in result['bass'][:5]:
            assert any(m==50 and abs(t-onset)<1e-7 for m,t,*_ in opening)
        print(label,round(cut,4),'new',Counter(x[0] for x in opening),
              'old',Counter(x[0] for x in reference['notes']),flush=True)
        readings[label]=dict(config=cfg,cut=cut,opening=opening,
            issued={k:result[k] for k in ('seed','sha256','notes','bass','length')},
            reference=reference['fresh']['bridge']['sha256'])
    print('native',save('native.json',dict(session=SESSION,checkpoint=PIN,manifest=manifest,
                                           reference=OLD,readings=readings)))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Run with assertions enabled')
    native()
