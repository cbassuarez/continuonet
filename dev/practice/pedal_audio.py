"""Compare the two Leonarda WebAudio renders at the three interior changes."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import wave

import numpy as np

HERE=Path(__file__).resolve().parent
LOCAL=HERE.parents[1]/'local/instrument_practice'
SR=44100


def load(folder,kind,count):
    report=json.loads((folder/'pedal.json').read_text())
    assert not report['errors'] and folder.name==report['session'][:12]
    r=report['presets'][kind]
    assert len(r['bass'])==count and 'seed=71111#' in r['url'] and '&s=71102&' in r['url']
    path=folder/('Leonarda-'+kind+'.wav')
    assert sha256(path.read_bytes()).hexdigest()==r['voice']['sha256']
    with wave.open(str(path),'rb') as w:
        assert (w.getframerate(),w.getsampwidth(),w.getnchannels())==(SR,2,2)
        signal=np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,2)
    return r,signal


def energy(signal,t,target):
    # Use the first sustained second after the onset, before the release.
    a=round((t+.18)*SR)
    frame=signal[a:a+SR].astype(float)
    power=abs(np.fft.rfft(frame*np.hanning(SR)[:,None],axis=0))**2
    f=np.fft.rfftfreq(SR,1/SR)
    return power[abs(f-target)<target*.012].sum()


def extract(audio,stop):
    # The comparison ends at the fifth barline, before the basses diverge.
    sample=audio[:round(stop*SR)].copy()
    fade=round(.09*SR)
    sample[-fade:]=np.rint(sample[-fade:]*np.linspace(1,0,fade)[:,None])
    return sample


def compare(before,after):
    freq=json.loads(subprocess.check_output(['node','--input-type=module','-e',
        "import { frequency } from './strings.js';console.log(JSON.stringify([61,58,61].map(frequency)))"],
        cwd=HERE))
    for kind in ('harpsichord','organ'):
        old,original=load(before,kind,18)
        new,candidate=load(after,kind,19)
        times=[]
        gains=[]
        for i,(key,hz) in enumerate(zip((61,58,61),freq),2):
            onset=next(on for m,on,off,_ in new['notes'] if m==key and new['bass'][i]<=on<new['bass'][i+1])
            assert not any(m==key and on<old['bass'][i+1] and off>old['bass'][i]
                           for m,on,off,_ in old['notes'])
            gain=10*np.log10(energy(candidate,onset,hz)/energy(original,old['bass'][i],hz))
            times.append(round(onset,3))
            gains.append(round(float(gain),1))
        print(kind,'change times',times,'energy gain in dB',gains,flush=True)
        assert min(gains)>6
        left=extract(original,old['bass'][5])
        right=extract(candidate,new['bass'][5])
        gap=np.zeros((round(.65*SR),2),dtype='<i2')
        pcm=np.concatenate([left,gap,right]).astype('<i2').tobytes()
        path=after/('Leonarda-'+kind+'-opening-pair.wav')
        with wave.open(str(path),'wb') as w:
            w.setparams((2,2,SR,0,'NONE','not compressed'))
            w.writeframes(pcm)
        with wave.open(str(path),'rb') as w:
            assert w.readframes(w.getnframes())==pcm
        print(path.name,'second reading starts at',round((len(left)+len(gap))/SR,3))


if __name__=='__main__':
    compare(LOCAL/sys.argv[1],LOCAL/sys.argv[2])
