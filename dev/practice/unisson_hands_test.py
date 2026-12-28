"""Bounded mechanical probes for a true stopped/open viol unison.

Run .venv/bin/python -IB dev/practice/unisson_hands_test.py from the checkout.
Uses synthetic grips only. The optional bank check reads metadata, never sound.
"""
from collections import Counter
from itertools import product
import json
import math
from pathlib import Path
from statistics import median
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT/'local/instrument_practice/unisson/physics'
sys.path.insert(0,str(ROOT/'pretrain/instrument_practice'))
import hands as h
import viol_gesture as v

PAIRS = {43: ((6,5),(5,0)), 48: ((5,5),(4,0)), 52: ((4,4),(3,0)),
         57: ((3,5),(2,0)), 62: ((2,5),(1,0))}
SPANS = (.0625,1/12,.100,.125,.200,.500)
EPS = 1e-9


def geometry():
    viable, rejected = {}, []
    for m in range(38,70):
        available = list(h.positions('viol',m))
        for a,b in product(available,repeat=2):
            if a[0]-b[0] != 1:
                continue
            grip = (a,b)
            if grip in h.shapes('viol',m,(m,)):
                assert m not in viable and h.fingering(grip) == (4,0)
                viable[m] = grip
            else:
                assert a[1] and b[1] and a[1]-b[1]>=4
                try:
                    v.play(grip,0.,1.)
                except ValueError as e:
                    assert 'finger span' in str(e)
                else:
                    raise AssertionError(grip)
                rejected.append(grip)
    assert viable == PAIRS and len(rejected) == 11
    return rejected


def sampler():
    # Run the real JS tuning and row chooser without creating an AudioContext.
    js = """
    import {readFileSync, existsSync} from 'node:fs';
    import {sounding, sample} from './strings.js';
    const path = '../../local/instrument_practice/banks/viol/manifest.json';
    const bank = existsSync(path) && JSON.parse(readFileSync(path,'utf8')).notes;
    const result = {};
    for (const [key,grip] of Object.entries(JSON.parse(readFileSync(0,'utf8')))) {
      const hz = grip.map(([course]) => sounding('viol',Number(key),course));
      const layers = bank && [0,1,2].map(layer => {
        const pair = grip.map(([course,f]) => sample(bank[key],{course,open:f === 0,layer}));
        return {
          sameFile: pair[0].file === pair[1].file || !!pair[0].sha256 && pair[0].sha256 === pair[1].sha256,
          courses: pair.map(r => r.course), open: pair.map(r => r.open), layers: pair.map(r => r.layer)
        };
      });
      result[key] = {hz,layers};
    }
    console.log(JSON.stringify(result));
    """
    data = json.loads(subprocess.check_output(['node','--input-type=module','--eval',js],
                                              input=json.dumps(PAIRS),cwd=HERE,text=True))
    for m,grip in PAIRS.items():
        d = data[str(m)]
        c,f = grip[0]
        x = h.fret_mm('viol',f)
        scale = h.SCALE_MM['viol']
        theoretical = h._cents(h.TUNINGS['viol'][c-1])-h._cents(m)+1200*math.log2(scale/(scale-x))
        actual = 1200*math.log2(d['hz'][0]/d['hz'][1])
        assert abs(actual-theoretical)<EPS and abs(actual)<1e-6
        d.update(fret_mm=x,offset_cents=actual)
        if m == 62 and d['layers']:
            assert all(not r['sameFile'] and r['courses']==[2,1] and r['open']==[False,True]
                       for r in d['layers'])
    return data


def contact(m,grip):
    # Match by course tag, never pitch. Two contacts share one hair path.
    for span,connected,strong in product((.2,1.,8.),(False,True),(False,True)):
        group,info,after = v.play(grip,0.,span,connected=connected,strong=strong)
        strokes = info['strokes']
        assert len(group)==2*len(strokes) and (len(strokes)>1)==(span==8.)
        assert [c['finger'] for c in info['contacts']]==[4,0]
        assert not info['division'] and not info['slur']
        assert after['shape']==[list(s) for s in grip]
        for i,stroke in enumerate(strokes):
            p,q = stroke['position']
            assert 0 <= min(p,q) <= max(p,q) <= v.HAIR
            assert abs(q-p-stroke['direction']*stroke['speed_m_s']*(stroke['off']-stroke['on']))<EPS
            if i:
                prev = strokes[i-1]
                assert prev['position'][1]==p and prev['direction']==-stroke['direction']
                assert abs(stroke['on']-prev['off']-v.TURN)<EPS
            low,high = group[2*i:2*i+2]
            assert low[:2]==high[:2]==[m,stroke['on']]
            assert low[2]<=high[2]==stroke['off']
            assert (low[2]==high[2])==(i<len(strokes)-1)
            for note,(course,fret) in zip((low,high),grip):
                tag = note[3]
                assert ((tag>>1)&7)==course and bool(tag&128)==(fret==0)
                assert (tag&1)==(stroke['direction']<0) and not tag&64
        assert after['pos']==strokes[-1]['position'][1]
        assert abs(after['idle']+group[-1][2]-span)<EPS
        assert v.quick_return(group,info,after,(.3,.6),{m%12}) is None
    # Native division deliberately exercised for routing safety only.
    plain,info,hand = v.play(grip,0.,1.,connected=True)
    split,div,after = v.play(grip,0.,1.,connected=True,lift=(.5,.75))
    assert div['division'] and after==hand and split[0]==plain[0]
    assert split[1]==[m,0.,.5,plain[1][3]] and split[2]==[m,.75,plain[1][2],plain[1][3]|64]
    exit_notes,exit_info,exit_hand = v.play(grip,0.,1.,connected=True,lift=(.5,.75),
                                           allow_return=lambda *args: False)
    assert exit_notes==split[:2] and exit_info['upperExit']==.5 and exit_hand['singleExit']
    assert abs(exit_hand['idle']+plain[0][2]-1.)<EPS and exit_hand['shape']==hand['shape']
    _,next_info,_ = v.play(grip[1:],1.,.5,exit_hand)
    assert next_info['crossing_s']==.016
    return dict(contacts=info['contacts'],tail_ms=1000*(plain[1][2]-plain[0][2]))


def transition(a,b,prior,span):
    try:
        notes,info,after = v.play(b,1.,span,prior,connected=True,strong=True)
    except ValueError as exc:
        if 'insufficient time for string or hand change' in str(exc):
            return None
        raise
    delay = info['delay_s']
    center = lambda g: sum(c for c,f in g)/len(g)
    cross = .016*abs(center(a)-center(b))
    assert not info['slur'] and abs(info['crossing_s']-cross)<EPS
    assert delay+prior['idle']+EPS >= max(cross,h.hand_release('viol',a,b),v.TURN)
    assert [n[0] for n in notes]==h.pitches('viol',b)
    assert all(abs(n[1]-1.-delay)<EPS and n[2]-n[1]>.010 for n in notes)
    assert after['shape']==[list(cf) for cf in b]
    return delay


def transfers(grip,ordinary,states,enter):
    # Contrast the same written pitch taken on the open course. A strong
    # connected bow excludes optional slurs in both branches.
    stats = {f'{1000*s:.3f}':Counter() for s in SPANS}
    boundaries = []
    for g in ordinary:
        a,b = (g,grip) if enter else (grip,g)
        c,d = (g,grip[1:]) if enter else (grip[1:],g)
        prior = states[a]
        wait = transition(a,b,prior,.5)
        # Both contacts need >10 ms after preparation and damping. The
        # connected release budget saturates at 20 percent of the span.
        damp = max(n['damp_s'] for n in v.play(b,0.,1.)[1]['contacts'])
        limit = min((wait+.010)/.8,wait+.010+damp)
        assert transition(a,b,prior,limit-1e-6) is None
        assert transition(a,b,prior,limit+1e-6) is not None
        boundaries.append(dict(grip=g,delay_ms=wait*1000,threshold_ms=limit*1000))
        for span,result in zip(SPANS,stats.values()):
            ok = transition(a,b,prior,span) is not None
            ref = transition(c,d,states[c],span) is not None
            assert ok==(span>limit) or abs(span-limit)<EPS
            result['both' if ok and ref else 'doubleOnly' if ok else 'openOnly' if ref else 'neither'] += 1
    worst = max(boundaries,key=lambda item:item['threshold_ms'])
    return dict(n=len(ordinary),counts=stats,worst=worst,
                medianDelay_ms=median(item['delay_ms'] for item in boundaries))


def d4_continuation(states):
    # The same A3 on an open course can follow very different positions.
    # Round-trip the real hand through a transport cut before asking for D4.
    a3,high = ((2,0),),((2,7),)
    pair = PAIRS[62]
    saved = v.play(a3,1.,1.,states[high],connected=True,strong=True)[2]
    retained = json.loads(json.dumps(saved,allow_nan=False))
    assert retained['neck']==states[high]['neck'] and not states[a3]['neck']
    fresh = transition(a3,pair,states[a3],.0625)
    assert fresh is not None and transition(a3,pair,retained,.0625) is None
    assert transition(a3,pair[1:],retained,.0625) is not None
    assert transition(a3,pair,v.rest(retained,.05),.0625) is not None
    late = transition(a3,pair,retained,.5)
    assert late>fresh and retained==saved
    # The next E4 on the same stopped course can be too quick even when
    # the change of bow plane is only half a course.
    assert transition(pair,high,states[pair],.0625) is None
    assert transition(pair[1:],high,states[pair[1:]],.0625) is not None
    return dict(fresh_ms=fresh*1000,retained_ms=late*1000,
                to_next_ms=transition(pair,high,states[pair],.5)*1000)


def main():
    rejected = geometry()
    data = sampler()
    ordinary = sorted({g for m in range(38,70) for g in h.options('viol',m,set(range(12)))})
    assert not set(ordinary).intersection(PAIRS.values())
    states = {g:v.play(g,0.,1.,connected=True,strong=True)[2] for g in ordinary+list(PAIRS.values())}
    prior = json.dumps(list(states.values()),allow_nan=False)
    for m,grip in PAIRS.items():
        data[str(m)].update(shape=grip,**contact(m,grip),
                            into=transfers(grip,ordinary,states,True),
                            out=transfers(grip,ordinary,states,False))
    data['62']['continuation'] = d4_continuation(states)
    assert json.dumps(list(states.values()),allow_nan=False)==prior
    report = dict(rejected_stopped_pairs=rejected,ordinary_by_size=Counter(map(len,ordinary)),pairs=data)
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'hands.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    print('PASS',len(PAIRS),'unisons x',len(ordinary),'ordinary grips x 2 directions x',len(SPANS),'spans')
    print('D4',json.dumps(data['62'],indent=2))


if __name__=='__main__':
    main()
