"""Trace a reported D3 transient from the source to the saved stereo files.

.venv/bin/python -IB dev/practice/sustain_tick.py
No audio output. All file reads are local. The only output is a JSON receipt.
"""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import wave

for var in ('OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS','OMP_NUM_THREADS'):
    os.environ[var]='1'
import numpy as np

LOCAL=Path(__file__).resolve().parents[2]/'local/instrument_practice'
LISTEN=LOCAL/'sustain/listen'
DEST=LOCAL/'sustain/tick'
BANK=LOCAL/'banks/viol'
FILE='viol-ord-Cs3-mf.flac'
FS=44100
TRIAL='60a3a281a0c0c167d1f23a45298bacd59cf3fc36c4f1af8fc4fc4bee06a05d54'
CONTROL='bd7d67e0fbf3eab281d61f8a87f643f431371cec6f7a8cbd9160181ae065b25f'


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def wav(path,channels):
    with wave.open(str(path)) as stream:
        assert stream.getparams()[:3]==(channels,2,FS)
        raw=np.frombuffer(stream.readframes(stream.getnframes()),'<i2')
    return raw.reshape(-1,channels).mean(axis=1)/32768.


def power(x):
    return float(10*np.log10(np.mean(x*x)+1.e-24))


def spectral(x):
    # Centered 128-sample Hann windows every two samples. Keep full bow and
    # local noise statistics separate, using the original pre-loop source.
    window=np.hanning(128)
    ticks=np.arange(round(.35*FS),round(3.55*FS),2)
    frames=np.lib.stride_tricks.sliding_window_view(x,128)[ticks-64]
    p=abs(np.fft.rfft(frames*window,axis=1))**2*2/(128*np.sum(window**2))
    f=np.fft.rfftfreq(128,1/FS)
    near=abs(ticks/FS-3.24)<.020
    around=(~near)&(abs(ticks/FS-3.24)<.23)
    result={}
    for lo,hi in ((1800,3000),(3000,5000),(5000,8000),(8000,12000),(12000,18000),(4800,12000)):
        use=(f>=lo)&(f<hi)
        levels=10*np.log10(p[:,use].sum(axis=1)+1.e-24)
        center=np.argmax(np.where(near,levels,-np.inf))
        db=levels[center]
        median=np.median(levels[around])
        # The contiguous above-threshold region that contains the local peak.
        over=levels>=median+6
        interval=None
        if over[center]:
            a=b=center
            while a>0 and over[a-1]:a-=1
            while b+1<len(over) and over[b+1]:b+=1
            interval=[ticks[a]/FS,ticks[b]/FS]
        result[f'{lo}-{hi}']=dict(at=ticks[center]/FS,dbFS=db,localMedian=median,
            aboveMedian=db-median,aboveLocalMax=db-levels[around].max(),
            aboveBodyMax=db-levels[~near].max(),over6=interval,
            strongestBin=f[use][np.argmax(p[center,use])])
    return result


def band(x):
    n=np.arange(-90,91)
    lp=lambda hz:2*hz/FS*np.sinc(2*hz/FS*n)
    return np.convolve(x,(lp(12500)-lp(4800))*np.hanning(len(n)),mode='same')


def align(signal,template,predicted):
    # Find an independent stereo-fold match within 14 ms of the direct path.
    width=len(template)//2
    ticks=np.arange(round(predicted*FS),round((predicted+.014)*FS))
    frames=np.lib.stride_tricks.sliding_window_view(signal,len(template))[ticks-width]
    scores=(frames@template)/np.linalg.norm(template)/np.linalg.norm(frames,axis=1)
    best=np.argmax(scores)
    return dict(at=ticks[best]/FS,lagMs=1000*(ticks[best]/FS-predicted),
                correlation=scores[best],otherMax=scores[abs(ticks-ticks[best])>20].max(),
                alignedPower=power(frames[best]))


def trace(name,index,reported,x,frame):
    signals={}
    receipts={}
    for folder,session in [('60930',TRIAL),('8855',CONTROL)]:
        root=LISTEN/folder
        row=json.loads((root/(name+'.json')).read_text())
        path=root/(name+'.wav')
        assert row['session']==session and digest(path)==row['voice']['sha256']
        signals[folder]=band(wav(path,2))
        receipts[folder]=row['voice']['strokes'][index]
    prior,trial=receipts['8855'],receipts['60930']
    assert prior['body']['loop'] and not trial['body']['loop']
    assert prior['file']==trial['file']==FILE and prior['solo'] and trial['solo']
    assert prior['on']==trial['on'] and prior['off']==trial['off']
    body=trial['body']
    restore=body['restored']
    rate=body['rate']
    # Map a time after the inserted section back through its actual length.
    local=frame/FS+restore['extension']
    predicted=body['at']+(local-body['offset'])/rate
    assert local>restore['seam']+restore['width']
    assert predicted+.014<trial['release']['at'] and frame/FS>prior['body']['loopEnd']
    t=np.arange(-441,441)*rate+frame
    ref=np.interp(t,np.arange(len(x)),x)
    comparison={k:align(signal,ref,predicted) for k,signal in signals.items()}
    actual=comparison['60930']['at']
    assert abs(actual-reported)<.003
    center=round(actual*FS)
    powerDb={folder:power(y[center-64:center+64]) for folder,y in signals.items()}
    return dict(contact=index,reported=reported,strokes=receipts,expected=predicted,
                untilRelease=trial['release']['at']-actual,match=comparison,
                atSameTimeDbFS=powerDb,changeDb=powerDb['60930']-powerDb['8855'])


def main():
    data=json.loads((BANK/'manifest.json').read_text())
    row=next(r for r in data['notes']['50'] if r['file']==FILE)
    path=BANK/FILE
    assert digest(path)==row['sha256']
    pcm=subprocess.check_output(['flac','--decode','--silent','--stdout','--force-raw-format',
                                 '--endian=little','--sign=signed',path])
    installed=np.frombuffer(pcm,'<i2')/32768.
    source=LOCAL/'sources/viol'/row['source']
    original=wav(source,1)[round(row['trim']*FS):]
    a,b=round(3.0*FS),round(3.5*FS)
    assert np.array_equal(original[a:b],installed[a:b])
    spec=spectral(original)
    center=round(spec['4800-12000']['at']*FS)
    x=band(original)
    frame=int(center-64+np.argmax(abs(x[center-64:center+64])))
    period=round(FS/row['hz'])
    cycles=[power(x[i-56:i+56]) for i in range(center-5*period,center+6*period,period)]
    # A stronger brief burst is compatible with mechanical noise. Test also
    # for clipping or an unusual single-sample discontinuity in the raw take.
    probe=original[frame-128:frame+129]
    body=original[round(.35*FS):round(3.55*FS)]
    sourceReport=dict(source=row['source'],sha256=digest(source),file=FILE,flacSHA256=row['sha256'],
        trim=row['trim'],equalFrames3to3_5=b-a,bandPeakFrame=frame,trimmedSeconds=frame/FS,
        rawSeconds=frame/FS+row['trim'],spectral=spec,phaseFrame=center,periodFrames=period,
        cycleDb=cycles,aboveEarlierMedian=cycles[5]-np.median(cycles[:5]),
        peakAmplitude=max(abs(probe)),maxJump=max(abs(np.diff(probe))),
        maxJumpInStroke=max(abs(np.diff(body))))
    result=dict(sampleRate=FS,script=digest(Path(__file__)),source=sourceReport,
                leonarda=trace('leonarda',2,8.0805,x,center),
                romanesca=trace('romanesca',5,14.7596,x,center))
    DEST.mkdir(exist_ok=True,parents=True)
    (DEST/'report.json').write_text(json.dumps(result,allow_nan=False,indent=1)+'\n')
    print('source',frame,frame/FS,spec['4800-12000'])
    for name in ('leonarda','romanesca'):
        print(name,result[name]['match'],result[name]['changeDb'])


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Run with assertions enabled')
    main()
