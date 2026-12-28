"""Check existing local recording credits, hashes and contrast in short listening windows.

Reads only the existing library. No audio, key estimates or training data are written.
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import subprocess

import numpy as np

LIBRARY = Path(__file__).resolve().parents[2]/'local/work/v15/corpus15'
SETS = {
    'commons': ('John Gibbons','CC0 1.0', ('w15_a130_01','w15_a130_03','w15_a130_07')),
    'imslp': ('Fernando De Luca','CC BY 3.0',tuple('i15_'+n for n in ('fr13','fr16','fr21','fc09','fc10','fc18'))),
}


def windows(path):
    # High-band novelty marks audible changes in the combined instrument.
    # This can include noise, releases and multiple stops in a single peak.
    sr=16000
    raw=subprocess.check_output(['ffmpeg','-v','error','-i',str(path),'-t','60','-ar',str(sr),
                                 '-ac','1','-f','f32le','-'])
    sound=np.frombuffer(raw,dtype='<f4')
    assert len(sound)>=sr*40 and np.isfinite(sound).all()
    frames=np.lib.stride_tricks.sliding_window_view(sound,512)[::160]
    mag=np.abs(np.fft.rfft(frames*np.hanning(512),axis=1))[:,32:193]
    flux=np.sum(np.maximum(0.,np.diff(np.log1p(mag*20),axis=0)),axis=1)
    # Keep a constant threshold within this track, then compare equal intervals.
    centre=np.median(flux)
    mad=np.median(abs(flux-centre))
    candidates=np.where(flux>centre+3*mad)[0]
    peaks=[]
    for i in candidates:
        if flux[i]==max(flux[max(0,i-4):i+5]):
            peaks.append((i+1)*.01+.016)
    bins=np.histogram(peaks,bins=[5,15,25,35])[0]
    return bins.tolist()


if __name__=='__main__':
    for folder,(credit,license_name,picks) in SETS.items():
        here=LIBRARY/folder
        records=json.loads((here/'index.json').read_text())
        counts=Counter()
        for key,item in records.items():
            if item['license']!=license_name or item['player']!=credit:
                continue
            assert item['instrument']=='harpsichord'
            path=here/(key+'.mp3')
            assert sha256(path.read_bytes()).hexdigest()==item['sha256'],key
            counts[item['url']]+=1
            if key in picks:
                print(key, windows(path), item['work'],flush=True)
        assert all(records[k]['license']==license_name for k in picks)
        print(credit,license_name,sum(counts.values()),dict(counts),flush=True)
