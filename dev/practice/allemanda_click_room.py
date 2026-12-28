"""Offline audit of the pinned, matched browser stereo comparison."""
import json
from hashlib import sha256
from pathlib import Path
import sys
from urllib.parse import urlsplit
import wave

sys.path.insert(0,str(Path(__file__).resolve().parent))
from allemanda_click import OUT, LISTEN, FILE
from sustain_tick import FS, np, band, digest, power

LABEL='Allemanda-71107'


def pcm(path,expected):
    with wave.open(str(path)) as f:
        assert f.getparams()[:3]==(2,2,FS)
        data=f.readframes(f.getnframes())
    assert sha256(data).hexdigest()==expected
    return np.frombuffer(data,'<i2').astype(float).reshape(-1,2)


def main():
    summary=json.loads((OUT/'summary.json').read_bytes())
    diagnostic=json.loads((OUT/'report.json').read_bytes())
    assert summary['modules']['strings.js']==diagnostic['oldStrings']
    assert summary['trialModules']['strings.js']==diagnostic['newStrings']
    run,=summary['runs']
    assert not run['changes'] and run['contacts']==111
    reference=json.loads((LISTEN/f'{LABEL}-56084.json').read_bytes())
    pair=pcm(OUT/f'{LABEL}-pair.wav',run['sha256'])
    assert len(pair)==round(12.6*FS) and not pair[6*FS:round(6.6*FS)].any()
    rows=[]
    signals=[]
    for idx,(port,pin) in enumerate(summary['mounts']):
        name=OUT/f'{LABEL}-{port}'
        row=json.loads(name.with_suffix('.json').read_bytes())
        assert row['pin']==pin and row['delta']==0 and row['exact'] and row['keyboardExact']
        assert row['fresh']['sha']==reference['fresh']['sha']
        assert row['fresh']['proposal']==reference['fresh']['proposal']
        assert row['fresh']['live']>0 and row['replay']['live']>0
        audio=name.with_suffix('.wav')
        assert digest(audio)==row['audio']['sha256']
        data=pcm(audio,row['audio']['pcmSHA256'])
        base=round(idx*6.6*FS)
        assert np.array_equal(data[:round(5.88*FS)],pair[base:base+round(5.88*FS)])
        rows.append(row)
        signals.append(data)
    original=pcm(LISTEN/f'{LABEL}-56084.wav',reference['audio']['pcmSHA256'])
    controlError=float(np.max(np.abs(original-signals[0])))
    assert controlError<=1
    a,b=rows
    assert a['fresh']['grips']==b['fresh']['grips']
    assert a['fresh']['config']==b['fresh']['config']
    for path in ('fresh','replay'):
        for k in ('notes','bass','closed','files','length'):
            assert a[path][k]==b[path][k]==reference[path][k]
    token=urlsplit(a['fresh']['link']).fragment
    assert token==urlsplit(b['fresh']['link']).fragment
    assert token==urlsplit(reference['fresh']['link']).fragment
    expected={r['i'] for r in diagnostic['offline'] if r['port']==56084}
    changed=set()
    crossed=set()
    maxError=0.
    for path in ('fresh','replay','stats'):
        for x,y in zip(a[path]['strokes'],b[path]['strokes'],strict=True):
            i=x['i']
            assert all(x[k]==y[k] for k in ('file','on','off','i','solo','cycles'))
            target=x['file']==FILE
            for role in ('body','release'):
                old,new=x[role].copy(),y[role].copy()
                maxError=max(maxError,abs(old.pop('at')-new.pop('at')))
                hx,hy=old.pop('channelHashes'),new.pop('channelHashes')
                assert old==new and (hx!=hy)==target
                if target:
                    assert hx==[diagnostic['archivedBuffer']]
                    assert hy==[diagnostic['decode'][0]['corrected']]
                    changed.add(i)
            if target:
                v=x['body']
                assert not v['loop'] and not v['restored']
                p,q=diagnostic['source']['frames']
                if v['offset']<p/FS and v['offset']+(x['off']-x['on'])*v['rate']>q/FS:
                    crossed.add(i)
    assert maxError<1e-7 and crossed==expected=={109,110}
    signals=[u/32768. for u in signals]
    upper=[np.stack([band(c) for c in u.T],axis=1) for u in signals]
    levels=[]
    for ref in diagnostic['offline']:
        if ref['port']!=56084:continue
        t=ref['heard']['at']
        # Centre the same 3 ms window on the source defect's midpoint.
        i=round(t*FS)+22
        def db(x,n):return power(x[i-n:i+n])
        def pairLevel(key,n):
            old,new=[db(x,n) for x in key]
            return dict(before=old,after=new,delta=new-old)
        cell=dict(i=ref['i'],original=t,corrected=t+6.6,
                  high3ms=pairLevel(upper,66),high10ms=pairLevel(upper,220),
                  all20ms=pairLevel(signals,441),all100ms=pairLevel(signals,2205))
        assert cell['high3ms']['delta']< -20 and abs(cell['all100ms']['delta'])<.1
        print(cell)
        levels.append(cell)
    result=dict(ports=summary['mounts'],pair=digest(OUT/f'{LABEL}-pair.wav'),
                sha=a['fresh']['sha'],proposal=a['fresh']['proposal'],contacts=run['contacts'],
                savedAddress=sha256(token.encode()).hexdigest(),sameReplay=True,
                controlDifferenceLsb=controlError,maxTimeError=maxError,
                changedBuffer=sorted(changed),crossed=sorted(crossed),levels=levels,
                source=digest(OUT/'report.json'),browser=digest(OUT/'summary.json'))
    (OUT/'room.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print('Changed buffers',sorted(changed),'played through',sorted(crossed),'clock delta',maxError)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Run with assertions enabled')
    main()
