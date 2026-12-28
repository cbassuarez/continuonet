"""Estimate decay losses without producing any new contact, fingering or audio.

Run .venv/bin/python -IB dev/practice/position_estimate.py. The only
substitution is the per-key power lookup, at the original note's age and
duration. Monitor the measured mixes from portable_pedal separately.
"""
from hashlib import sha256
import json
from math import log10
from pathlib import Path
from statistics import mean, median
import sys

HERE=Path(__file__).resolve().parent
TABLE=HERE.parents[1]/'pretrain/instrument_practice'
sys.path[:0]=[str(HERE),str(TABLE)]
from portable_pedal import LOCAL, OUT as CAPTURES, REFERENCE, SESSION, OLD, LEVELS
from portable_pedal_room import flags, RATE, HOP
import forecast

OUT=LOCAL/'position167/estimate'
RANGES=(9,12,15)
KEYS=(50,57,62,65,69,74)
ROLES={50:0,62:1,74:1,65:2,57:3,69:3}
FIELDS=('AoverD3','AoverAllD','AoverBoth','Dweak','Fweak','Aweak','balanced')


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def stamp(obj):
    return sha256(json.dumps(obj,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def db(p):
    return 10*log10(max(p,1e-20))


def held(m,t):
    return forecast.room.held(forecast.keys()[m],1000*t)


def loss(m,t):
    return held(m,.1)-held(m,t)


def curves():
    result={}
    for m in KEYS:
        # First sampled crossing is descriptive. The recorded keys need not
        # decay monotonically and a later partial can rise above the threshold.
        def crossing(size):
            return next((j/40 for j in range(4,479) if loss(m,j/40)>=size),None)
        result[m]=dict(start=held(m,.1),first12=crossing(12),first20=crossing(20),
                       losses={t:round(loss(m,t),3) for t in (.5,1,1.5,2,2.5,3,4)})
    return result


def estimate(notes,times,lookup,match_attack):
    # The frame labels are always the original pitch classes. Only this scalar
    # lookup can select a different calibrated envelope. No trial score exists.
    energy=[[0.,0.,0.,0.] for _ in times]
    for m,on,off,tag in notes:
        assert tag==0 and m in ROLES
        ref=lookup.get(m,m)
        assert ref%12==m%12 and (m not in (50,65) or ref==m)
        scale=10**((held(m,.1)-held(ref,.1))/10) if match_attack else 1.
        for t,frame in zip(times,energy,strict=True):
            if on<=t<=off+.7:
                frame[ROLES[m]]+=scale*forecast.power(ref,t-on,off-on)
    return [(db(lo),db(lo+hi),db(f),db(a)) for lo,hi,f,a in energy]


def classify(frames,margin=12):
    bins=[flags(*frame,margin) for frame in frames]
    return {k:[v[k] for v in bins] for k in FIELDS}


def seconds(frames,margin=12):
    return {k:round(sum(v)*HOP,5) for k,v in classify(frames,margin).items()}


def scores(frames):
    return {margin:seconds(frames,margin) for margin in RANGES}


def compare(pred,actual):
    """Duration errors and separate placement errors on actual readings."""
    truth=classify(actual)
    metrics={}
    for k,marks in classify(pred).items():
        false=sum(x and not y for x,y in zip(marks,truth[k],strict=True))
        missed=sum(y and not x for x,y in zip(marks,truth[k],strict=True))
        metrics[k]=dict(delta=round((false-missed)*HOP,5),
                        extra=round(false*HOP,5),missed=round(missed*HOP,5))
    # Relative levels largely cancel common compressor gain. Use only windows
    # where the two compared roles clear the gate in both measurements.
    gaps={}
    for name,i,j in [('A-D3',3,0),('A-D',3,1),('A-F',3,2),('F-D',2,1)]:
        errors=[(p[i]-p[j])-(q[i]-q[j]) for p,q in zip(pred,actual,strict=True)
                if min(p[i],p[j],q[i],q[j])>-55]
        gaps[name]=dict(windows=len(errors),
                        medianAbsolute=round(median(map(abs,errors)),3) if errors else None,
                        meanAbsolute=round(mean(map(abs,errors)),3) if errors else None)
    return dict(seconds=metrics,relativeDb=gaps)


def observed(split,roles,upper):
    cols=split['columns']
    i,j=cols.index('D3'),cols.index('D5' if upper else 'D4')
    actual,power,times=[],[],[]
    assert split['delay']==roles['delay']==264
    for r,g in zip(split['rows'],roles['rows'],strict=True):
        frame,d,f,a=g
        assert r[0]==frame
        times.append(.05+(frame-split['delay'])/RATE)
        actual.append((r[i],d,f,a))
        power.append((r[i],db(10**(r[i]/10)+10**(r[j]/10)),r[cols.index('F4')],
                      r[cols.index('A4' if upper else 'A3')]))
    return times,actual,power


def evaluate(notes,pair,historical,target,upper):
    identity=stamp(notes)
    assert {n[0] for n in notes}==({50,65,69,74} if upper else {50,57,62,65})
    times,actual,power=observed(pair['split'],pair['roles'],upper)
    for measured,expected in [(actual,target['coherent']['12']),(power,target['power12'])]:
        assert seconds(measured)=={k:expected[k]['seconds'] for k in FIELDS}
    predicted=estimate(notes,times,{},False)
    metrics=dict(unchanged=scores(predicted))
    root,fifth=({74:62},{69:57}) if upper else ({62:74},{57:69})
    for label,ref in [('upperD',root),('A',fifth),('upperDandA',root|fifth)]:
        metrics[label]=dict(raw=scores(estimate(notes,times,ref,False)),
                            matched=scores(estimate(notes,times,ref,True)))
    measured=dict(coherent=scores(actual),power=seconds(power),error=compare(predicted,actual),
                  powerError=compare(predicted,power))
    if historical:
        oldtime,oldactual,_=observed(*historical,False)
        assert oldtime==times
        measured['olderRoom']=dict(coherent=scores(oldactual),error=compare(predicted,oldactual))
    assert stamp(notes)==identity
    return dict(openingSHA256=identity,notes=len(notes),windows=len(times),
                short=sum(off-on<.375 for m,on,off,k in notes),
                long=sum(off-on>12 for m,on,off,k in notes),metrics=metrics,
                observed=measured,unshifted=seconds(estimate(notes,[t+264/RATE for t in times],{},False)))


def decompose(old,new,method,margin):
    # Symmetric two-factor decomposition averages both orders of substitution.
    # Switch between previously observed attack schedules only in the totals.
    A=old['metrics']['unchanged'][margin]
    B=old['metrics']['upperDandA'][method][margin]
    C=new['metrics']['upperDandA'][method][margin]
    D=new['metrics']['unchanged'][margin]
    out={}
    for field in FIELDS:
        observed=new['observed']['coherent'][margin][field]-old['observed']['coherent'][margin][field]
        position=((B[field]-A[field])+(D[field]-C[field]))/2
        timing=((C[field]-A[field])+(D[field]-B[field]))/2
        total=D[field]-A[field]
        assert abs(position+timing-total)<1e-8
        out[field]=dict(observed=round(observed,5),model=round(total,5),
                        envelope=round(position,5),schedule=round(timing,5),
                        unmodelled=round(observed-total,5))
    return out


def main():
    refs=read(CAPTURES/'native.json')
    report=read(CAPTURES/'room.json')
    assert refs['session']==report['session']==SESSION
    assert refs['reference']==report['reference']==OLD
    hashes={name:digest(TABLE/name) for name in
            ('exchange_levels.json','forecast.json','exchange_levels.py','forecast.py')}
    params=read(TABLE/'forecast.json')
    assert params['parent']==hashes['exchange_levels.json']
    for key,name in [('input','long_keys.json'),('original','keys.json')]:
        path=LOCAL/'low_fifth'/name
        assert digest(path)==params[key] and read(path)['session']==OLD
    sources=forecast.room.calibration()['sources']
    rows=[]
    for amount,verified in zip(LEVELS,report['rows'],strict=True):
        assert amount==verified['level']
        label=f'pedal-{amount}'
        file=label+'.json'
        assert digest(CAPTURES/file)==verified['receipt']
        run=read(CAPTURES/file)
        previous=read(REFERENCE/file)
        grouped=read(REFERENCE.parents[1]/'listen/65445'/file)
        assert run['session']==SESSION and previous['session']==grouped['session']==OLD
        assert run['item']['cfg']==previous['config']==grouped['config']
        assert previous['fresh']['bridge']['sha256']==verified['refMidi']
        assert previous['notes']==grouped['notes']
        assert run['fresh']['bridge']['notes']==refs['readings'][label]['issued']['notes']
        assert sources['audio.js']==previous['manifest']['audio.js']!=run['manifest']['audio.js']
        for r in (previous,run):
            for k in ('instrument.json','samples/room.flac'):
                assert sources[k]==r['manifest'][k]
            for k,v in r['fresh']['recordings'].items():
                assert sources['samples/'+k+'.mp3']==v
        old=evaluate(previous['notes'],run['previous'],(previous['probe'],grouped['probe']),
                     verified['cases']['R120sameRoom'],False)
        new=evaluate(refs['readings'][label]['opening'],run['current'],None,
                     verified['cases']['R167'],True)
        parts={k:{m:decompose(old,new,k,m) for m in RANGES} for k in ('raw','matched')}
        rows.append(dict(level=amount,R120=old,R167=new,change=parts))
        print(amount,parts['raw'][12]['balanced'])
        for label,v in [('R120',old),('R167',new)]:
            print(label,v['observed']['coherent'][12]['balanced'],v['metrics']['unchanged'][12]['balanced'],
                  [(k,r['raw'][12]['balanced'],r['matched'][12]['balanced'])
                   for k,r in v['metrics'].items() if k!='unchanged'])
    packet=dict(calibration=hashes,native=digest(CAPTURES/'native.json'),room=digest(CAPTURES/'room.json'),
                session=SESSION,reference=OLD,curves=curves(),rows=rows)
    OUT.mkdir(parents=True,exist_ok=True)
    path=OUT/'analysis.json'
    payload=json.dumps(packet,allow_nan=False,indent=1)+'\n'
    if path.exists():
        assert path.read_text()==payload
    else:
        with path.open('x') as f:
            f.write(payload)
    print('SHA-256',digest(path))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Keep checks enabled')
    main()
