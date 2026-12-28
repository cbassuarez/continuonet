"""Exercise the mounted continuity sampler without any device, network or browser."""
from pathlib import Path
import json
import os
import sys
from unittest.mock import patch
import subprocess

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from handoff_panel import FLAGS
for k,v in dict(FLAGS,HANDOFF=1,SUSTAIN=2 if os.environ.get('CONTINUONET_SUSTAIN')=='2' else 1).items():
    os.environ['CONTINUONET_'+k]=str(v)
import preview
import sustain_patch

if __name__=='__main__':
    assert __debug__ and preview.SUSTAIN
    files,meta=preview.snapshot()
    with patch.object(preview,'SUSTAIN',False):
        base,old=preview.snapshot()
    assert {k for k in files if files[k]!=base.get(k)}=={'audio.js','plain/audio.js','strings.js','checkpoint.json',
           'recorded/viol/sustain.wav','recorded/viol/sustain.json'}
    assert set(base)<=set(files)
    assert meta['recordings']==old['recordings']
    for artifact in ('sustain.json','sustain.wav'):
        read=Path.read_bytes
        def mismatch(p):
            raw=read(p)
            return raw+b'x' if p.name==artifact else raw
        with patch.object(Path,'read_bytes',mismatch):
            try:
                sustain_patch.install(base.copy(),preview.serve.edit)
            except ValueError as ex:
                assert 'bow' in str(ex)
            else:
                raise AssertionError('Corrupt bow data was mounted')
    root=sustain_patch.CALIBRATION.parent
    assert (root/'inventory/strings.mjs').read_bytes()==base['strings.js']
    assert (root/'inventory/manifest.json').read_bytes()==base['recorded/viol/manifest.json']
    (root/'calibration/strings.mjs').write_bytes(files['strings.js'])
    player=root/'calibration/player'
    player.mkdir(exist_ok=True)
    (player/'package.json').write_text('{"type":"module"}\n')
    for name,data in files.items():
        if name.endswith('.js') and '/' not in name:
            (player/name).write_bytes(files.get('plain/'+name,data))
    print('mounted',meta['session'],'parent',old['session'],flush=True)
    subprocess.run(['node',HERE/'sustain_test.mjs'],check=True,cwd=HERE.parents[1])
