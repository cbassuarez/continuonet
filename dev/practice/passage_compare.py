"""Make level-matched comparisons from the two verified WebAudio rerenders.

.venv/bin/python -IB dev/practice/passage_compare.py 267186624096 4e5588c0207f
"""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import subprocess
import sys
import wave
import numpy as np

LOCAL=Path(__file__).resolve().parents[2]/'local/instrument_practice'
SR=44100


def wav(samples):
    with BytesIO() as stream:
        with wave.open(stream,'wb') as w:
            w.setparams((2,2,SR,0,'NONE','not compressed'))
            assert abs(samples).max()<1
            w.writeframes(np.rint(samples*32768).clip(-32768,32767).astype('<i2').tobytes())
        return stream.getvalue()


def lufs(samples):
    result=subprocess.run(['ffmpeg','-hide_banner','-nostats','-i','pipe:0',
             '-af','ebur128=framelog=verbose','-f','null','-'],input=wav(samples),
             stderr=subprocess.PIPE,check=True)
    return float(re.findall(r'I:\s+(-?[\d.]+) LUFS',result.stderr.decode())[-1])


def take(folder,name):
    item=folder/('passage-'+name)
    report=json.loads(item.with_suffix('.json').read_text())
    assert report['session'].startswith(folder.name) and not report['errors'] and not report['blocked']
    data=item.with_suffix('.wav').read_bytes()
    assert report['voice']['sha256']==sha256(data).hexdigest()
    with wave.open(BytesIO(data)) as w:
        assert (w.getnchannels(),w.getsampwidth(),w.getframerate())==(2,2,SR)
        samples=np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,2)/32768.
    if name.startswith('changing'):
        # Hear the lead-in and next grip around the long F. Fade only these cuts.
        samples=samples[round((report['bass'][2]-.12)*SR):round((report['bass'][4]+1.5)*SR)]
        k=round(.04*SR)
        ramp=np.linspace(0.,1.,k)[:,None]
        samples[:k]*=ramp
        samples[-k:]*=ramp[::-1]
    return report,samples


def pair(control,trial,name):
    reports,clips=zip(take(control,name),take(trial,name))
    a,b=reports
    assert a['config']==b['config']
    for key in ('audio','instrument'):assert a['manifest'][key]==b['manifest'][key]
    loud=list(map(lufs,clips))
    gains=[round(min(loud)-x,1) for x in loud]
    scaled=[clip*10**(gain/20) for clip,gain in zip(clips,gains,strict=True)]
    final=list(map(lufs,scaled))
    assert abs(final[0]-final[1])<=.2
    pause=np.zeros((round(.72*SR),2))
    now=(len(scaled[0])+len(pause))/SR
    out=trial/('pair-'+name+'.wav')
    out.write_bytes(wav(np.concatenate([scaled[0],pause,scaled[1]])))
    meta=dict(sessions=[r['session'] for r in reports],instrument=a['manifest']['instrument'],
        sources=[r['voice']['sha256'] for r in reports],beforeLUFS=loud,gainDB=gains,
        afterLUFS=final,trialStart=round(now,3),sha256=sha256(out.read_bytes()).hexdigest())
    out.with_suffix('.json').write_text(json.dumps(meta,indent=1)+'\n')
    print(out,meta['trialStart'],loud,final)


if __name__=='__main__':
    control,trial=sys.argv[1:]
    assert all(re.fullmatch('[0-9a-f]{12}',d) for d in (control,trial))
    for name in ('pedal-100','pedal-75','changing-100-71128'):
        pair(LOCAL/control,LOCAL/trial,name)
