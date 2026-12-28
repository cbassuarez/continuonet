"""Compare the sounding bass with the octave in the same recorded chord.

After separate shared-gain renders, run .venv/bin/python -IB dev/practice/balance_bass.py
No acoustic decisions or corrections feed back into the player from here.
"""
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
from collections import defaultdict

ROOT=Path(__file__).resolve().parents[2]/'local/instrument_practice/balance'
OUT=ROOT/'register'
PINS={'63814':'6a1dc5aeab3f','65445':'cb08837e124b'}
STEP=.025


def flags(low,a,octave,f,summed,margin):
    soft,bright=min(a,octave,f),max(a,octave,f)
    together=soft>-55 and bright-soft<=margin
    low_exposed=a>-55 and a>low+margin
    combined=a>-55 and a>summed+margin
    return dict(aboveLow=low_exposed,aboveCombined=combined,
                aboveLowOnly=low_exposed and not combined,
                upperTogether=low_exposed and together,
                upperOverBass=together and soft>low+margin)


def runs(times,bass):
    intervals=[]
    for t in times:
        start,stop=round(t-STEP/2,6),round(t+STEP/2,6)
        if intervals and intervals[-1][1]==start:
            intervals[-1][1]=stop
        else:
            intervals.append([start,stop])
    def at(pair):
        start,stop=pair
        return dict(start=start,stop=stop,length=round(stop-start,5),
                    bar=sum(t<=start for t in bass))
    spans=[at(pair) for pair in intervals]
    return dict(seconds=round(len(times)*STEP,5),longest=max(spans,key=lambda s:s['length'],default=None),
                runs=spans)


def measure(port):
    folder=OUT/port
    raw=(folder/'frames.json').read_bytes()
    data=json.loads(raw)
    assert data['session'].startswith(PINS[port]) and data['sr']==44100
    assert data['width']==.1 and data['hop']==STEP and data['columns']==['center','D3','A3','D4','F4']
    readings={}
    for r in data['results']:
        amount=round(r['level']*100)
        name=f'pedal-{amount}'
        ref=json.loads((ROOT/'listen'/port/(name+'.json')).read_bytes())
        assert ref['session']==data['session'] and ref['fresh']['bridge']['sha256']==r['hash']
        assert ref['bass']==r['bass'] and r['cut']==ref['cut']==r['bass'][5]
        assert ref['probe']['columns']==['frame','D','F','A']
        tests={k:defaultdict(list) for k in (9,12,15)}
        diffs=[]
        for i,(split,both) in enumerate(zip(r['rows'],ref['probe']['rows'],strict=True)):
            t,low,a,octave,f=split
            n,summed,f2,a2=both
            assert all(isfinite(x) for x in split+both)
            assert abs(t-(.05+i*STEP))<.00002 and abs((t-.05)*44100-n)<=1.1
            # The two independent renders share the actual mix compressor.
            if max(a,a2)>-65:diffs.append(abs(a-a2))
            if max(f,f2)>-65:diffs.append(abs(f-f2))
            for k,group in tests.items():
                for key,include in flags(low,a,octave,f,summed,k).items():
                    row=group[key]
                    if include:row.append(round(.05+i*STEP,6))
        assert max(diffs)<.05, (name,max(diffs))
        readings[amount]=dict(hash=r['hash'],bass=r['bass'][:6],upperCheck=max(diffs),
             margins={k:{m:runs(v,r['bass']) for m,v in group.items()} for k,group in tests.items()})
    assert set(readings)==({25,75} if port=='63814' else {0,25,50,75,100})
    return dict(session=data['session'],frames=sha256(raw).hexdigest(),readings=readings)


def main():
    assert __debug__
    assert flags(-46,-23,-22,-21,-22,12)['upperOverBass']
    assert not flags(-46,-23,-22,-37,-22,12)['upperOverBass']
    assert not flags(-36,-24,-25,-26,-25,12)['aboveLow']
    assert not flags(-75,-54,-58,-53,-58,12)['upperTogether']
    assert runs([.05,.075,.125],[0])['longest']['length']==.05
    report={port:measure(port) for port in PINS}
    for port,d in report.items():
        for level,r in d['readings'].items():
            if level in (25,75):
                assert r['bass']==report['63814']['readings'][level]['bass']
            stats=r['margins'][12]
            print(port,level,{m:s['seconds'] for m,s in stats.items()},
                  'longest',stats['upperOverBass']['longest'])
    (OUT/'bass.json').write_text(json.dumps(report,indent=1,allow_nan=False)+'\n')


if __name__=='__main__':
    main()
