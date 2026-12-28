"""Compare the restored bow with and without the local high-band attenuation."""
from pathlib import Path
import json
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from sustain_tick import FS, DEST, FILE, LISTEN, TRIAL, band, digest, np, power
from sustain_room import clip

REPAIRED='e9af31f26f64bf97eaf7e4e8ac92e38037dacef15f3907fba872faaf4ddc684d'


def low(x):
    k=np.arange(-110,111)
    s=2*3000/FS
    w=s*np.sinc(s*k)*np.hanning(len(k))
    return np.convolve(x,w/w.sum(),mode='same')


def measure(name,spot):
    base,old=clip(name,'60930')
    out,new=clip(name,'61483')
    receipts=[json.loads((LISTEN/folder/(name+'.json')).read_bytes()) for folder in ('60930','61483')]
    a,b=receipts
    assert a['session']==TRIAL and b['session']==REPAIRED
    assert a['request']==b['request'] and a['fresh']['sha']==b['fresh']['sha']
    assert a['fresh']['grips']==b['fresh']['grips']
    changed=[]
    for p,q in zip(old,new,strict=True):
        for key in ('file','on','off','i'):
            assert p[key]==q[key]
        corrected=p['file']==FILE and bool(p['body']['restored'])
        for role in ('body','release'):
            before,after=p[role].copy(),q[role].copy()
            assert (before.pop('channelHashes')!=after.pop('channelHashes'))==corrected
            assert before==after
        if corrected:
            changed.append(p['i'])
    result=dict(hashes=[r['voice']['sha256'] for r in receipts], buffers=changed,
                residualDb=power(base-out), maxSteps=float(abs(base-out).max()*32768))
    if spot is None:
        assert not changed and result['maxSteps']<=1
        return result
    assert spot['contact'] in changed
    t=spot['match']['60930']['at']
    j=round(t*FS)
    metrics=[]
    for signal in (base,out):
        local=signal[j-4410:j+4410].mean(axis=1)
        upper=band(local)
        lower=low(local)
        mid=slice(4410-64,4410+64)
        w=slice(4410-970,4410+970)
        metrics.append(dict(upper=power(upper[mid]),low=power(lower[w]),whole=power(local[w]),
                            upperPeak=power(upper[4370:4450])))
    result.update(time=t,before=metrics[0],after=metrics[1],
                  delta={key:metrics[1][key]-v for key,v in metrics[0].items()})
    return result


def main():
    evidence=json.loads((DEST/'report.json').read_bytes())
    assert evidence['script']==digest(HERE/'sustain_tick.py')
    cases={name:measure(name,evidence.get(name)) for name in ['leonarda','romanesca','d2']}
    for name,data in cases.items():
        print(name,data['buffers'],data.get('delta',data['maxSteps']))
        if name!='d2':
            assert data['delta']['upper'] < -6
            assert abs(data['delta']['low']) < .05
            assert abs(data['delta']['whole']) < .05
    result=dict(old=TRIAL,repair=REPAIRED,source=digest(DEST/'report.json'),
                helper=digest(HERE/'sustain_soften.js'),cases=cases)
    (DEST/'repair.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')


if __name__=='__main__':
    assert __debug__
    main()
