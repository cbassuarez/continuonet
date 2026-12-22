"""Listen to Stith separately (excerpts.py). These are new study performances."""
import json
import os
from pathlib import Path
import sys

import numpy as np
from build import ENGINE, ROOT, RUN

sys.path.insert(0,str(ENGINE))
os.chdir(ENGINE)
import adapter, acoustics11, assess10, gait12, keyaudit, micro, record, sound
from instrument import render as r

BANK = ROOT/'local/pretrain/round-009/audio-player/instrument'
assert (BANK/'samples.json').read_bytes()==(ENGINE/'instrument/samples.json').read_bytes()
r.HERE = BANK
LISTEN = RUN/'listen'
LISTEN.mkdir(exist_ok=True)
SEED = 122201


def store(path, x, mp3=False):
    args,raw = r.audio(x)
    fmt = ['-map_metadata','-1','-fflags','+bitexact','-flags:a','+bitexact']
    r.ff('-v','error','-y',*args,*fmt,'-c:a','pcm_s24le',str(path.with_suffix('.wav')),data=raw)
    if mp3:
        r.ff('-v','error','-y',*args,*fmt,'-b:a','256k',str(path.with_suffix('.mp3')),data=raw)
    return dict(seconds=len(x)/r.SR,integrated_lufs_and_peak_dbtp=r.meter(x))


def rendered(p, midi):
    assert assess10.encode(p)==midi
    t,sec = record.clock(p)
    dur = sec(p['length'])+1.8
    x = np.zeros((r.frames(dur+.65),2),dtype=np.float32)
    upper = acoustics11.registered(p)
    for j,n in enumerate(p['actions']):
        a,b = [r.frames(.13+sec(n[k])) for k in ['on','end']]
        m = n['m']
        def mix(z,start):
            end=min(len(x),start+len(z))
            x[start:end]+=z[:end-start]
        mix(r.voice('harpsichord',m,b-a),a)
        if upper[j]:
            mix(acoustics11.octave(False,m,b-a),a)
        mix(.36*r.sample('release',m),b)
    x = sound.room(x[:r.frames(dur)])
    x[-r.frames(.22):]*=np.linspace(1,0,r.frames(.22))[:,None]
    return x


def gain(xs):
    measures = [r.meter(x) for x in xs]
    return 10**(min(-19.8-max(v[0] for v in measures),-2.4-max(v[1] for v in measures))/20)


def review():
    changes = json.loads((RUN/'playback.json').read_text())['ornaments']['lines']
    selected = next(x for x in changes if x['reviewable'])
    case = selected['case']
    arms = ['baseline','ornaments']
    takes = [json.loads((RUN/a/(case+'.json')).read_text()) for a in arms]
    assert takes[0]['registration']==takes[1]['registration']
    # The live player can react to a different gesture in later bars.
    # Check the entire tempo prefix through the last audible sample.
    clocks = [[v for v in record.clock(p)[0] if v[1] <= selected['end']+1.4]
              for p in takes]
    assert clocks[0] == clocks[1]
    full = [rendered(p,(RUN/a/(case+'.mid')).read_bytes()) for a,p in zip(arms,takes)]
    # Room tails from preceding events stay in both excerpts.
    start = selected['start']+.13
    end = selected['end']+.13
    a,b = r.frames(start-1.4),r.frames(end+1.4)
    excerpts = [x[a:b].copy() for x in full]
    assert not np.array_equal(*excerpts)
    assert np.max(np.abs(excerpts[0][:r.frames(1.3)]-excerpts[1][:r.frames(1.3)]))<2.e-5
    g = gain(full+excerpts)
    summaries = []
    for arm,x,v in zip(arms,full,excerpts):
        edge = r.frames(.065)
        v[:edge]*=np.linspace(0,1,edge)[:,None]
        v[-edge:]*=np.linspace(1,0,edge)[:,None]
        summaries.append(dict(full=store(RUN/arm/case,x*g,True),
                              excerpt=store(RUN/arm/'excerpt',v*g)))
    return dict(case=case, slot=selected['slot'], target_at=1.4, samples=summaries)


def study():
    # Two bars of paired steps with the same outer notes. The last two bars
    # put a long neighbor switch above an unchanged cadential bass.
    adapter.ARM='pairs'
    q = .68
    events = []
    diagnostics = []
    def put(m,t,u):
        assert u-t>.035
        events.append((m,t,u-t,m<54))
    for j,keys in enumerate([[72,74,76,77,79,77,76,74,72],
                             [72,74,76,77,79,81,83,81,79,77,76,74,72,71,69,71,72]]):
        n=len(keys)-1
        timing=gait12.phrase([i*4*q/n for i in range(n+1)],keys,4*q,
            np.random.default_rng([SEED,j]),bind=True,timing='inegal',
            bpm=60/q,meter=4,beat=0,accent=True)
        assert timing and len(timing['pairs'])==n//2
        offset=j*4*q
        for m,t,u in zip(keys[:-1],timing['on'],timing['off']):
            put(m,offset+t,offset+u)
        diagnostics.append(dict(keys=keys,on=timing['on'],pairs=timing['pairs']))
        put(48,offset,offset+1.89*q)
        put(43,offset+2*q,offset+3.9*q)
    keys = [72,74]*4+[72,71,72,71,72]
    gaps = micro.redistribute(adapter.model(),keys,[1.50/12]*12,np.random.default_rng(SEED))
    starts = np.r_[0.,np.cumsum(gaps)]
    for m,t,u in zip(keys,starts,[*starts[1:],2.2]):
        put(m,8*q+t,8*q+u-.022)
    diagnostics.append(dict(keys=keys,gaps=gaps))
    put(48,8*q,8*q+2.10)
    put(43,8*q+2.2,8*q+2.65)
    put(71,8*q+2.2,8*q+2.65)
    for m in (48,64,67,72):
        put(m,12*q,14*q)
    events.sort(key=lambda e:e[1])
    for i,(m,t,d,bass) in enumerate(events):
        for k,a,u,_ in events[:i]:
            if k==m:
                assert t-a>=.147 and t-(a+u)>=.05
    x = r.mix(events,['harpsichord'],60)+.36*r.mix(events,['release'],60)
    x = sound.room(x)
    return dict(audio=store(LISTEN/'C-study',x*gain([x]),True),quarter=q,
                planned=diagnostics, contacts=events)


if __name__=='__main__':
    info = dict(study=study(),review=review())
    (RUN/'audio.json').write_text(json.dumps(info,indent=2)+'\n')
    print(info['review'],info['study']['audio'])
