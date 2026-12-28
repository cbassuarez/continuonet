"""Verify the paired Chrome renders at their *actual* playback rates.

.venv/bin/python -IB dev/practice/allemanda_rates.py 48000 88200 96000
Requires the separate opt-in, muted browser captures at each specified rate.
The original 44.1 kHz receipts are reference inputs only.
"""
import json
from hashlib import sha256
from pathlib import Path
import sys
from urllib.parse import urlsplit
import wave

sys.path.insert(0,str(Path(__file__).resolve().parent))
from allemanda_click import OUT, FILE
from sustain_tick import np, digest, power

RATES=(48000,88200,96000)
LABEL='Allemanda-71107'


def data(path):
    return json.loads(path.read_bytes())


def pcm(path,rate,expected):
    with wave.open(str(path),'rb') as w:
        assert w.getparams()[:3]==(2,2,rate)
        raw=w.readframes(w.getnframes())
    assert sha256(raw).hexdigest()==expected
    return np.frombuffer(raw,'<i2').astype(float).reshape(-1,2)


def band(samples,rate):
    radius=round(90*rate/44100)
    n=np.arange(-radius,radius+1)
    low=lambda hz:2*hz/rate*np.sinc(2*hz/rate*n)
    return np.convolve(samples,(low(12500)-low(4800))*np.hanning(len(n)),mode='same')


def buffers(rows,rate,frames):
    # Use the two real resampled FLAC decodes. No assumed match to the
    # separate, synthetic resampling check at any of these sample rates.
    a,b=(r['stats']['windowPCM'] for r in rows)
    for k in ('length','sampleRate','channels','lo','hi','prefix','suffix'):
        assert a[k]==b[k],k
    assert a['sampleRate']==rate and a['channels']==1
    assert abs(a['length']-192717*rate/44100)<=1
    old,new=(np.asarray(w['region'],dtype='<f4').astype(float) for w in (a,b))
    assert len(old)==len(new)==a['hi']-a['lo']
    assert np.isfinite(old).all() and np.isfinite(new).all()
    diff=np.flatnonzero(old!=new)+a['lo']
    assert len(diff)>0,'Unchanged target sample'
    # Validate the entire blend against the original decoded neighbours.
    ratio=rate/44100
    start=round((frames[0]-1-24-17)*ratio)+1
    stop=round((frames[1]+24+17)*ratio)
    assert start<=diff[0] and diff[-1]<stop
    ix=np.arange(start,stop)
    t=ix/ratio
    curve=lambda x:.5-.5*np.cos(np.pi*np.clip(x,0,1))
    weight=curve(np.minimum(t-(frames[0]-25)+17,(frames[1]+24)+17-t)/17)
    w=curve((t-(frames[0]-1))/45)
    pos=np.arange(a['lo'],a['hi'])
    left=np.interp(ix-425*ratio,pos,old)
    right=np.interp(ix+424*ratio,pos,old)
    intended=old.copy()
    intended[ix-a['lo']]=(1-weight)*intended[ix-a['lo']]+weight*((1-w)*left+w*right)
    error=float(np.max(np.abs(intended.astype('<f4').astype(float)-new)))
    assert error<1.e-7
    return dict(original=a['sha'],corrected=b['sha'],frames=a['length'],prefix=a['prefix'],
                suffix=a['suffix'],start=int(diff[0]),stop=int(diff[-1])+1,count=len(diff),
                independentFloatError=error),old,a['lo']


def match(signal,source,origin,start,mid,body,rate):
    # Predict source time from the specific AudioBufferSourceNode and find
    # the direct signal through the room using local normalized correlation.
    speed=body['rate']
    pred=body['at']-start+(mid-body['offset'])/speed
    span=round(rate*.010)
    where=mid*rate-origin+np.arange(-span,span)*speed
    template=np.interp(where,np.arange(len(source)),band(source,rate))
    centers=np.arange(round(pred*rate),round((pred+.014)*rate))
    clips=np.lib.stride_tricks.sliding_window_view(signal,len(template))[centers-span]
    scores=(clips@template)/(np.linalg.norm(template)*np.linalg.norm(clips,axis=1))
    idx=int(np.argmax(scores))
    at=int(centers[idx])
    return at,dict(predictedMid=pred,heardMid=at/rate,lagMs=1000*(at/rate-pred),
                   correlation=float(scores[idx]),playbackRate=speed,offset=body['offset'])


def check(rate):
    assert rate in RATES
    folder=OUT/str(rate)
    summary=data(folder/'summary.json')
    reference=data(OUT/'summary.json')
    diagnostic=data(OUT/'report.json')
    assert summary['sr']==rate
    for k in ('mounts','modules','trialModules','sustain','fade','silence'):
        assert reference[k]==summary[k]
    run,=summary['runs']
    assert not run['changes'] and run['contacts']==111 and run['duration']==6
    assert run['exact']==run['keyboardExact']==[True,True]
    pair=pcm(folder/f'{LABEL}-pair.wav',rate,run['sha256'])
    assert len(pair)==round(rate*12.6) and not pair[6*rate:round(6.6*rate)].any()
    rows=[]
    signals=[]
    for j,(port,pin) in enumerate(summary['mounts']):
        path=folder/f'{LABEL}-{port}'
        r=data(path.with_suffix('.json'))
        archive=data(OUT/(path.name+'.json'))
        assert r['pin']==pin and r['exact'] and r['keyboardExact'] and r['delta']==0
        for k in ('seed','sha','proposal','grips','config'):
            assert r['fresh'][k]==archive['fresh'][k]
        for stage in ('fresh','replay'):
            assert r[stage]['live']>0
            for k in ('notes','bass','closed','files','length'):
                assert r[stage][k]==archive[stage][k]
        assert urlsplit(r['fresh']['link']).fragment==urlsplit(archive['fresh']['link']).fragment
        path=path.with_suffix('.wav')
        assert digest(path)==r['audio']['sha256']
        raw=pcm(path,rate,r['audio']['pcmSHA256'])
        assert len(raw)==6*rate
        at=round(j*6.6*rate)
        assert np.array_equal(raw[:round(5.88*rate)],pair[at:at+round(5.88*rate)])
        signals.append(raw/32768.)
        rows.append(r)
    delta=abs(signals[0]-signals[1])*32768
    threshold=run['delta']
    assert np.count_nonzero(delta)==threshold['changed'] and delta.max()==threshold['maxLsb']
    assert abs(power(delta/32768)-threshold['deltaDb'])<1e-7
    assert int(np.where(delta>1)[0][0])/rate==threshold['first']
    frames=diagnostic['source']['frames']
    measured,source,origin=buffers(rows,rate,frames)
    maxTime=0.
    stages={}
    for stage in ('fresh','replay','stats'):
        x,y=[r[stage]['strokes'] for r in rows]
        assert len(x)==len(y)==111
        changes=set()
        hits=set()
        actual=set()
        for i,(s,t) in enumerate(zip(x,y,strict=True)):
            assert s['i']==t['i']==i
            for k in ('on','off','file','solo'):
                assert s[k]==t[k]
            target=s['file']==FILE
            for role in ('body','release'):
                a,b=s[role].copy(),t[role].copy()
                actual.add(a['sampleRate'])
                if stage=='stats':
                    assert a['sampleRate']==b['sampleRate']==rate
                    assert a['rate']==rows[0]['fresh']['strokes'][i][role]['rate']
                maxTime=max(maxTime,abs(a.pop('at')-b.pop('at')))
                xh,yh=a.pop('channelHashes'),b.pop('channelHashes')
                assert a==b and (xh!=yh)==target,(stage,i,role)
                if target:
                    changes.add(i)
                    if stage=='stats':
                        assert xh==[measured['original']] and yh==[measured['corrected']]
                        assert a['frames']==measured['frames']
            if target:
                v=s['body']
                assert not v['loop'] and not v['restored']
                end=v['offset']+(s['release']['at']-v['at'])*v['rate']
                if v['offset']<frames[0]/44100 and end>frames[1]/44100:
                    hits.add(i)
        assert len(actual)==1 and hits=={109,110} and len(changes)==10
        stages[stage]=dict(rate=actual.pop(),bufferChanges=sorted(changes),crossed=sorted(hits))
    assert maxTime<1e-7
    upper=[np.stack([band(ch,rate) for ch in z.T],axis=1) for z in signals]
    levels=[]
    for i in (109,110):
        stroke=rows[0]['stats']['strokes'][i]
        mid=sum(frames)/(2*44100)
        center,alignment=match(upper[0].mean(axis=1),source,origin,run['start'],mid,stroke['body'],rate)
        def measure(signals,ms):
            n=round(ms*rate/2000)
            a,b=(power(s[center-n:center+n]) for s in signals)
            return dict(before=a,after=b,delta=b-a)
        cell=dict(i=i,**alignment,high3ms=measure(upper,3),high10ms=measure(upper,10),
                  all20ms=measure(signals,20),all100ms=measure(signals,100))
        assert abs(cell['lagMs']-6)<.15 and cell['correlation']>.8,cell
        assert cell['high3ms']['delta']< -20 and abs(cell['all100ms']['delta'])<.1,cell
        levels.append(cell)
        print(rate,i,cell,flush=True)
    out=dict(ports=summary['mounts'],sampleRate=rate,browser=digest(folder/'summary.json'),
             contacts=111,signalDelta=threshold,pair=digest(folder/f'{LABEL}-pair.wav'),
             sha=rows[0]['fresh']['sha'],proposal=rows[0]['fresh']['proposal'],
             maxTimeError=maxTime,stages=stages,buffer=measured,levels=levels)
    payload=json.dumps(out,indent=2,allow_nan=False)+'\n'
    path=folder/'room.json'
    if path.exists():
        assert path.read_text()==payload
    else:
        with path.open('x') as file:
            file.write(payload)


if __name__=='__main__':
    assert __debug__
    for sr in list(map(int,sys.argv[1:])) or RATES:
        check(sr)
