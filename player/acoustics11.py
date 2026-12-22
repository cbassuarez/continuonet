"""Audio-only right-hand registration and measurements of the performed cadences.

An extra rank follows the original key-down and key-up, including ties. There
are no extra MIDI events or extra mechanical key returns. Run this file with
--test to exercise both instruments in a private temporary directory.
"""
from functools import lru_cache
from math import log10
import numpy as np
from instrument import render as r


def registered(p):
    reg=p.get('registration') or {}
    if reg.get('rank','8')!='8+4':
        return [False]*len(p['actions'])
    start=reg['from_event']
    return [n['hand']=='R' and not n['bass'] and n['event']>=start for n in p['actions']]


@lru_cache(49)
def pluck(m):
    # The kit has no sampled 4' choir. Double the rate of *this key's*
    # already tuned pluck with a band-limited resampler. This also halves
    # the decay time and avoids switching timbres at the top of the bank.
    x=r.sample('harpsichord',m)
    # A string's pitch changes slightly through its decay. The doubled
    # rate samples a later part of the decay during the tuning window.
    # Estimate drift on that window, then resample the full-band signal.
    shift=r.cents(x[::2],2*r.target(m))
    rate=round(2*r.SR*2**(-shift/1200))
    args,data=r.audio(x)
    raw=r.ff(*args,'-af',f'asetrate={rate},aresample={r.SR}:filter_size=64',
             '-f','f32le','-',data=data)[0]
    return np.frombuffer(raw,dtype='<f4').reshape(-1,2)


def octave(organ,m,n):
    if organ:
        # Independent recorded 4' attack, pipe speech, matching and release.
        # render.sample already sets its level below the recorded 8'.
        return r.voice('organ4',m,n)
    # Editorial balance and jack spacing. The second string is damped on
    # the same key lift as the first one, after a slightly later pluck.
    delay=min(r.frames(.0017),n//2)
    y=pluck(m)[:n-delay+r.frames(.22)]
    out=np.zeros((delay+len(y),2),dtype=np.float32)
    out[delay:]=.38*y
    if len(out)>n:
        tau=np.interp(m,[42,74],[.026,.013])
        out[n:]*=np.exp(-np.arange(len(out)-n)/(tau*r.SR))[:,None]
    return out


def rms(x):
    return round(10*log10(max(1.e-16,float(np.mean(x*x,dtype=np.float64)))),4)


def occupancy(intervals,frames):
    # Key lifts precede attacks at the very same frame.
    changes=sorted(edge for lo,hi in intervals for edge in ((lo,1),(hi,-1)))
    count=peak=0
    for _,change in changes:
        count+=change
        peak=max(peak,count)
    return round(sum(hi-lo for lo,hi in intervals)/frames,4),peak


def measure(p,x,sec,upper,offset):
    """Slot boundaries follow the rendered tempo map, not nominal beats."""
    frame=lambda q:r.frames(offset+sec(q))
    actions=p['actions']
    notes=[(frame(n['on']),frame(n['end']),n['hand']=='R',u)
           for n,u in zip(actions,upper)]
    keys=sorted(set(n['m'] for n,flag in zip(actions,upper) if flag))
    rank=("recorded organ4" if p['instrument']=='organ' else
          "modelled harpsichord octave, drift-corrected 2x rate, gain 0.38, second jack delayed 1.7 ms")
    report=dict(upper_rank_notes=sum(upper),upper_rank=rank if keys else None,
                upper_rank_target_hz={str(k):2*r.target(k) for k in keys},pairs=[],
                method="Stereo RMS and sample peak in dBFS after room and gain, before MP3. "
                       "Half-open figure spans include preceding tails. Matched onset windows "
                       "last up to 180 ms. Key counts include ties, attacks count new keys only. "
                       "Upper rank notes count new right-hand rank attacks. Mean ranks counts "
                       "keyed strings or pipes before decay and excludes release noise.")
    def bounds(i):
        slot=p['structure'][i]
        return frame(slot['t']),frame(slot['t']+slot['d'])
    def stats(idx,lo,hi,w):
        overlap=[(a,b,right,extra) for a,b,right,extra in notes if b>lo and a<hi]
        starts=[q for q in overlap if q[0]>=lo]
        intervals=[(max(lo,a),min(b,hi)) for a,b,_,_ in overlap]
        avg,peak=occupancy(intervals,hi-lo)
        rh,high=occupancy([k for k,n in zip(intervals,overlap) if n[2]],hi-lo)
        ranks,_=occupancy(intervals+[k for k,n in zip(intervals,overlap) if n[3]],hi-lo)
        y=x[lo:hi]
        return dict(slot=idx,start_frame=lo,end_frame=hi,seconds=round((hi-lo)/r.SR,6),
                    rms_dbfs=rms(y),onset_rms_dbfs=rms(y[:w]),
                    peak_dbfs=round(20*log10(max(1.e-8,float(np.max(np.abs(y))))),4),
                    attacks=len(starts),rh_attacks=sum(n[2] for n in starts),
                    upper_rank_notes=sum(n[3] for n in starts),held_in=len(overlap)-len(starts),
                    mean_keys=avg,max_keys=peak,mean_rh_keys=rh,max_rh_keys=high,mean_ranks=ranks)
    for pair in p.get('cadence_pairs',[]):
        i,j=pair['approach'],pair['arrival']
        a,b=bounds(i);c,d=bounds(j)
        w=min(r.frames(.18),b-a,d-c)
        if w<=0 or max(b,d)>len(x):
            raise ValueError(f'Cadence outside rendered audio at slots {i}, {j}')
        first=stats(i,a,b,w);last=stats(j,c,d,w)
        delta={k:round(last[k]-v,4) for k,v in first.items()
               if k not in ('slot','start_frame','end_frame')}
        report['pairs'].append(dict(kind=pair.get('kind'),level=pair.get('level'),
                 onset_frames=w,approach=first,arrival=last,arrival_minus_approach=delta))
    return report


def test():
    """Require identical written MIDI for legacy, 8' only and 8'+4' audio."""
    from copy import deepcopy
    from pathlib import Path
    from tempfile import TemporaryDirectory
    import json
    import record,tuning9
    from play import perform
    for instrument in ('harpsichord','organ'):
        organ=instrument=='organ'
        demo=json.loads(Path('inputs/demos.json').read_text())['six']
        demo.update(instrument=instrument,right='coupled')
        original=perform(**demo)
        original.pop('registration',None)
        original.pop('cadence_pairs',None)
        with TemporaryDirectory(prefix='registration11-') as tmp,tuning9.inside(tmp):
            midi=[];mp3=[]
            for stem,rank in [('legacy11',None),('solo11','8'),('duo11','8+4')]:
                p=deepcopy(original)
                if rank:
                    p.update(registration=dict(rank=rank,from_event=4),
                             cadence_pairs=[dict(approach=4,arrival=5)])
                record.export(p,stem)
                midi.append(Path('listening',stem+'.mid').read_bytes())
                mp3.append(Path('listening',stem+'.mp3').read_bytes())
                data=json.loads(Path('results',stem+'.json').read_text())
                if rank is None:
                    assert 'acoustics' not in data
                    continue
                info=data['acoustics']
                pair=info['pairs'][0]
                count=sum(n['hand']=='R' and n['event']>=4 for n in p['actions'])
                assert count and info['upper_rank_notes']==(count if rank=='8+4' else 0)
                assert info['upper_rank_notes']==sum(pair[side]['upper_rank_notes'] for side in ('approach','arrival'))
                for side in ('approach','arrival'):
                    row=pair[side]
                    assert -100<row['rms_dbfs']<row['peak_dbfs']<0
                    assert row['max_keys']>=row['mean_keys']>0
                    assert row['attacks']==sum(n['i']==row['slot'] for n in p['actions'])
            assert midi[0]==midi[1]==midi[2] and mp3[0]==mp3[1]!=mp3[2]
            print(instrument,info['upper_rank_notes'],pair['arrival_minus_approach'])
        errors=[]
        for m in range(36,85):
            z=octave(organ,m,r.frames(1.65))
            freq,_=tuning9.measure(z,m+12)
            errors.append(abs(tuning9.cents(freq/tuning9.expected(m+12))))
        print(instrument,'max cents',max(errors))
        assert max(errors)<1.0
    # A tie crossing the manual switch has no second attack. Bass and
    # added left-hand keys do not get the upper rank.
    p=dict(registration=dict(rank='8+4',from_event=2),actions=[
        dict(hand=h,bass=b,event=k,through=2)
        for h,b,k in [('R',0,1),('L',1,2),('L',0,2),('R',0,2)]])
    assert registered(p)==[False,False,False,True]


if __name__=='__main__':
    import sys
    if '--test' in sys.argv:test()
