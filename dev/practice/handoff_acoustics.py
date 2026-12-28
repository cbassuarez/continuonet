"""Local, single-thread dry-key diagnostic. No performance data or renderer.

Run .venv/bin/python -IB dev/practice/handoff_acoustics.py
Reads the installed MP3s with libsndfile and independently checks the 100 ms
envelope landmarks used by the practice player. All times below are seconds.
"""
import ctypes as ct
import hashlib
import json
import os
from pathlib import Path

for var in ('VECLIB_MAXIMUM_THREADS','OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[var]='1'

import numpy as np

ROOT=Path(__file__).resolve().parents[2]
SITE=Path(os.environ.get('CONTINUONET_SITE',ROOT.parent/'cbassuarez.github.io'))/'public/labs/continuonet'
OUT=ROOT/'local/instrument_practice/handoff/acoustics'
REF=json.loads((ROOT/'pretrain/round116/decay.json').read_bytes())
MAP=json.loads((SITE/'instrument.json').read_bytes())['keys']
KEYS=sorted(map(int,MAP))
NAMES=sorted({row['harpsichord'][0] for row in MAP.values()})
AGES=np.arange(0,4.001,.025)
GRID=np.arange(0,4.001,.25)
TIMES=np.r_[.05,.125,np.arange(.25,4.501,.25)]
WINDOWS={'body':(.04,.24),'attack':(0.,.12),'later':(.14,.34)}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class AudioInfo(ct.Structure):
    _fields_=[('frames',ct.c_int64)]+[(k,ct.c_int) for k in
                                     ('rate','channels','format','sections','seekable')]


def sources():
    lib=ct.CDLL(os.getenv('SNDFILE_LIB','/opt/homebrew/lib/libsndfile.dylib'))
    lib.sf_open.argtypes=(ct.c_char_p,ct.c_int,ct.POINTER(AudioInfo))
    lib.sf_open.restype=ct.c_void_p
    lib.sf_readf_float.argtypes=(ct.c_void_p,ct.c_void_p,ct.c_int64)
    lib.sf_readf_float.restype=ct.c_int64
    lib.sf_close.argtypes=(ct.c_void_p,)
    lib.sf_version_string.restype=ct.c_char_p
    data={}
    for name in NAMES:
        path=SITE/'samples'/(name+'.mp3')
        assert digest(path)==REF['samples'][name]
        info=AudioInfo()
        f=lib.sf_open(bytes(path),16,ct.byref(info))
        assert f
        try:
            assert info.rate==44100 and info.channels==2
            raw=np.empty((info.frames,info.channels),dtype=np.float32)
            assert lib.sf_readf_float(f,raw.ctypes.data,info.frames)==info.frames
        finally:
            lib.sf_close(f)
        power=np.square(raw,dtype=np.float64).mean(axis=1)
        data[name]=np.r_[0.,power.cumsum()]
    return data,lib.sf_version_string().decode()


def level(data,m,t,dt):
    """Energy over [t,t+dt) on a down key with no octave coupler."""
    name,rate,gain=MAP[str(m)]['harpsichord']
    energy=data[name]
    hz=rate*44100
    a,b=np.rint(hz*np.array([t,t+dt])).astype(int).clip(0,len(energy)-1)
    return gain+10*np.log10(np.maximum(1e-12,(energy[b]-energy[a])/(hz*dt)))


def measure(data):
    assert len(KEYS)==51 and len(NAMES)==25
    marks={}
    for m in KEYS:
        old=REF['keys'][str(m)]
        seconds=(len(data[old['sample']])-1)/(old['rate']*44100)
        t=np.arange(.05,seconds,.025)
        curve=level(data,m,t-.05,.1)
        peak=curve.max()
        assert abs(peak-old['peak'])<.01 and round(seconds*1000)==old['ms']
        for loss in [20,30,40]:
            crossing=t[curve>=peak-loss][-1]
            assert abs(crossing*1000-old['last'+str(loss)])<26,(m,loss,crossing)
        # Sample the existing 100 ms envelope at age + 125 ms. A 125 ms
        # center lies on the original 25 ms grid. No calibration on examples.
        coarse=np.round(np.interp(GRID+.125,t,curve,right=-120),1)
        # Preserve the build-up. Many bass notes get stronger between 50
        # and 125 ms, so a running minimum from the attack biases the bass.
        envelope=np.round(np.interp(TIMES,t,curve,right=-120),1)
        full=np.interp(AGES+.125,t,curve,right=-120)
        at12=AGES[full>=full[0]-12][-1]
        marks[m]=dict(source=old['sample'],life=old['last30']/1000,
                      last20=old['last20']/1000,peak=old['peak'],at12=round(float(at12),3),
                      dB=coarse.tolist(),envelope=envelope.tolist())
    return marks


def contrasts():
    # All available transpositions, both qualities, three spreads. Compare
    # the held third against the newly struck bass, fifth or octave.
    cases=set()
    for root in KEYS:
        for spread in [0,12,24]:
            for interval in [3,4]:
                tone=root+spread+interval
                if tone not in KEYS:
                    continue
                for other in [root,root+spread+7,root+spread+12]:
                    if other in KEYS:
                        cases.add((tone,other))
    return sorted(cases)


def metrics(y,pred,threshold=12):
    y,pred=np.broadcast_arrays(y,pred)
    poor=y < -threshold
    warn=pred < -threshold
    miss=float((~warn & poor).sum()/poor.sum())
    false=float((warn & ~poor).sum()/(~poor).sum())
    # A clipped magnitude error prevents fully spent samples dominating.
    mae=float(np.abs(np.clip(y,-36,12)-np.clip(pred,-36,12)).mean())
    return {k:round(v,5) for k,v in dict(balanced=1-(miss+false)/2,
            missed=miss,falseAlarm=false,mae=mae).items()}


def compare(data,marks):
    cases=contrasts()
    rows=np.array([m-KEYS[0] for m,_ in cases])
    attack=np.array([m-KEYS[0] for _,m in cases])
    def column(key):
        return np.array([marks[m][key] for m in KEYS])[:,None]
    curves=np.array([np.minimum.accumulate(marks[m]['dB']) for m in KEYS])
    coarse=np.array([np.interp(AGES,GRID,c) for c in curves])
    dense=np.array([level(data,m,AGES+.075,.1) for m in KEYS])
    predictions={
        'membership':np.zeros_like(AGES),
        'ageOnly':-10*AGES,
        'life30':-30*AGES/column('life')[rows],
        'life20':-20*AGES/column('last20')[rows],
        'life20AndEntry':coarse[rows,:1]-coarse[attack,:1]-20*AGES/column('last20')[rows],
        'life12':-12*AGES/column('at12')[rows],
        'life12AndEntry':coarse[rows,:1]-coarse[attack,:1]-12*AGES/column('at12')[rows],
        'quarterSecond':coarse[rows]-coarse[attack,:1],
        'fullEnvelope':dense[rows]-dense[attack,:1]}
    targets={}
    for name,(a,b) in WINDOWS.items():
        # Evaluate the same compact envelope at the center of the requested
        # time window, relative to each key's individual actual onset.
        aligned=np.array([np.interp(AGES+(a+b)/2,TIMES,marks[m]['envelope']) for m in KEYS])
        predictions['aligned']=aligned[rows]-aligned[attack,:1]
        live=np.array([level(data,m,AGES+a,b-a) for m in KEYS])
        y=live[rows]-live[attack,:1]
        targets[name]={str(threshold):{method:metrics(y,p,threshold)
                       for method,p in predictions.items()} for threshold in [9,12,15]}
        if name=='body':
            byNote={}
            for m in sorted(set(x for x,_ in cases)):
                where=rows==m-KEYS[0]
                byNote[m]={method:metrics(y[where],np.broadcast_to(p,y.shape)[where])
                           for method,p in predictions.items()}
            for m,record in marks.items():
                record['body']=np.round(live[m-KEYS[0],::10],2).tolist()
    return dict(pairs=len(cases),ages=len(AGES),targets=targets,byNote=byNote)


def main():
    assert digest(SITE/'instrument.json')==REF['site']
    data,decoder=sources()
    marks=measure(data)
    report=compare(data,marks)
    report.update(decoder=decoder,site=REF['site'],keys=marks,windows=WINDOWS,
                  marksSeconds=GRID.tolist(),envelopeSeconds=TIMES.tolist(),ageStep=.025)
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'report.json').write_text(json.dumps(report,indent=1,allow_nan=False)+'\n')
    print(decoder,len(KEYS),len(NAMES),report['pairs'],len(AGES))
    for key,score in report['targets']['body']['12'].items():
        print(key,score)
    for m in [50,53,57,62,65,69,74]:
        print(m,marks[m]['life'],marks[m]['at12'],marks[m]['body'][:9])


if __name__=='__main__':
    main()
