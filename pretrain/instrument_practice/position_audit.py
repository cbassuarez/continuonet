"""Read-only audit of alternative positions in the native bass viol readings."""
import argparse
from collections import Counter, defaultdict
from fractions import Fraction
from hashlib import sha256
import json
from math import log2
from pathlib import Path
from statistics import median
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DEV = ROOT/'dev/practice'
BANK = ROOT/'local/instrument_practice/banks/viol/manifest.json'
sys.path[:0] = [str(HERE), str(DEV)]
from form_test import bridge
from hands import TUNINGS, frame, hand_release, pitches, positions, shapes, utility
from fit_hands import first_features, FIRST

LAYERS = ('p','mf','f')


def samples():
    # Ask the current renderer which row it would play at each position and layer.
    code = """
      import { readFileSync } from 'node:fs';
      import { sample, sounding } from './dev/practice/strings.js';
      const { notes, requests } = JSON.parse(readFileSync(0,'utf8'));
      console.log(JSON.stringify(requests.map(([m,c,f,layer]) => [
        notes[m].indexOf(sample(notes[m],{course:c,layer,open:f===0})),sounding('viol',m,c)
      ])));
    """
    raw = BANK.read_bytes()
    notes = json.loads(raw)['notes']
    requests = [(int(m),c,f,d) for m in notes for c,f in positions('viol',int(m)) for d in range(3)]
    rows = json.loads(subprocess.check_output(['node','--input-type=module','-e',code],cwd=ROOT,
                       input=json.dumps(dict(notes=notes,requests=requests)),text=True))
    lookup = {}
    for (m,c,f,d),(i,hz) in zip(requests,rows,strict=True):
        assert i>=0 and TUNINGS['viol'][c-1]+f==m
        bank = notes[str(m)]
        direct = [r for r in bank if (r.get('course'),r.get('fret'))==(c,f)]
        r = bank[i]
        status = ('direct' if r in direct else 'unknown' if not r.get('recordedCourse')
                  else 'same_course_only' if r['recordedCourse']==c else 'other_course')
        lookup[c,f,d] = dict(file=r['file'],hz=hz,status=status,layer=r['layer'],
                              any=bool(direct),exact=any(x['layer']==LAYERS[d] for x in direct))
    return sha256(raw).hexdigest(),lookup


def contacts(grip):
    return tuple(map(tuple,grip['shape'])) if grip else ()


def plane(s):
    return sum(c for c,f in s)/len(s)


def change(a,b):
    return abs(plane(a)-plane(b)) if a and b else 0.


def distribution(xs):
    if not xs:
        return {}
    ys = sorted(xs)
    return dict(n=len(xs),median=round(median(xs),3),p95=round(ys[int(.95*(len(xs)-1))],3),
                maximum=round(max(xs),3))


def replay_excursion(score,result,j,other):
    """Keep the incoming bow state. Change one stop and check the landing after it."""
    import figures
    import viol_gesture
    grips = result['trace']['grips']
    prior,middle,following = grips[j-1:j+2]
    meter = str(score['meter'])
    beats = float(Fraction(meter))*4 if '/' in meter else float(meter)
    groups = defaultdict(list)
    for slot in figures.read(score['text'],score['key'],beats)['slots']:
        groups[slot.event].append(slot)
    clock = result['bass']+[result['length']]
    def span(g):
        i = g['event']
        return (clock[i+1]-clock[i])/len(groups[i])
    stroke = prior['strokes'][-1]
    run = 1
    while grips[j-run]['slur']:
        run += 1
    initial = dict(pos=stroke['position'][1],direction=stroke['direction'],speed=stroke['speed_m_s'],
                   idle=middle['at']-prior['until'],run=run,span=span(prior),neck=prior['neck_m'],
                   shape=prior['shape'])
    connected = score['style'] in ('air','loure','sarabande','sicilienne','pavane')

    def play(shape,original):
        state,wait = initial,[]
        for g,x in ((middle,shape),(following,contacts(following))):
            strong = groups[g['event']][g['part']].beat==0
            notes,info,state = viol_gesture.play(x,g['at'],span(g),state,connected=connected,strong=strong)
            if original:
                assert abs(info['delay_s']-g['delay_s'])<1e-8
                assert abs(max(row[2] for row in notes)-g['until'])<1e-8
                assert [z['dynamic'] for z in info['strokes']]==[z['dynamic'] for z in g['strokes']]
            wait.append(round(info['delay_s']*1000,3))
        return wait
    return dict(baseline=play(contacts(middle),True),alternative=play(other,False))


def audit(seed,details):
    digest,sample = samples()
    scores = json.loads(subprocess.check_output(['node',DEV/'form_test.mjs'],cwd=ROOT))
    api = bridge('viol')
    # Baseline only, local to this audit process. No player or bank bytes change.
    import string_player
    string_player.RESPONSE = False
    weights = json.loads((HERE/'hands.json').read_text())['viol']['weights']
    groups = dict(single=Counter(),double=Counter())
    by_piece,by_pitch = {},defaultdict(Counter)
    outgoing,steps = Counter(),Counter()
    observed,frames = defaultdict(list),Counter()
    examples,rows = [],[]
    for name,score in scores.items():
        result = json.loads(api['realize'](json.dumps(dict(score,instrument='viol',seed=seed))))
        assert 'error' not in result, (name,result.get('error'))
        grips = result['trace']['grips']
        piece = by_piece[name] = Counter()
        for m,on,off,tag in result['notes']:
            c,d = (tag>>1)&7,(tag>>4)&3
            f = m-TUNINGS['viol'][c-1]
            assert (not f)==bool(tag&128)
            row = sample[c,f,d]
            outgoing[row['status']] += 1
            outgoing['total'] += 1
            outgoing['requested_layer'] += row['layer']==LAYERS[d]
            outgoing['direct_requested_layer'] += row['status']=='direct' and row['layer']==LAYERS[d]
        for j,g in enumerate(grips):
            s = contacts(g)
            prev = contacts(grips[j-1]) if j else ()
            nxt = contacts(grips[j+1]) if j+1<len(grips) else ()
            keys = tuple(g['pitches'])
            d = g['strokes'][0]['dynamic']
            choices = shapes('viol',keys[0],keys[1:])
            assert s in choices and 1<=len(choices)<=2
            assert all(tuple(pitches('viol',x))==keys for x in choices)
            other = next((x for x in choices if x!=s),())
            def coverage(x):
                options = [sample[c,f,d] for c,f in x]
                return dict(any=all(r['any'] for r in options),exact=all(r['exact'] for r in options),
                            direct=all(r['status']=='direct' for r in options))
            selected = coverage(s)
            counts = groups['single' if len(s)==1 else 'double']
            counts['grips'] += 1
            counts['physical_'+str(len(choices))] += 1
            frames[frame(s) if any(f for c,f in s) else 'open'] += 1
            piece['grips'] += 1
            piece['alternative'] += bool(other)
            pitch = by_pitch['+'.join(map(str,keys))]
            pitch['grips'] += 1
            pitch['open'] += any(not f for c,f in s)
            pitch['chosen_'+'+'.join(str(c) for c,f in s)] += 1
            for k,v in selected.items():
                counts['chosen_'+k] += v
            if prev:
                crossing = change(prev,s)
                assert abs(.016*crossing-g['crossing_s'])<1.e-8
                ms = 1000*hand_release('viol',prev,s)
                steps['total'] += 1
                steps['same_plane'] += crossing==0
                steps['same_grip'] += s==prev
                steps['across_multiple'] += crossing>1
                steps['hand_motion'] += ms>0
                steps['delay'] += g['delay_s']>0
                steps['slur'] += g['slur']
                steps['initial_placement'] += g['neck_m']>0 and grips[j-1]['neck_m']==0
                steps['shift_between_frames'] += 0<grips[j-1]['neck_m']!=g['neck_m']
                for label,x in [('hand_ms',ms),('delay_ms',1000*g['delay_s']),
                                ('crossing_ms',1000*g['crossing_s']),
                                ('neck_mm',1000*abs(g['neck_m']-grips[j-1]['neck_m']))]:
                    if x>0:
                        observed[label].append(x)
            record = dict(name=name,event=g['event'],part=g['part'],keys=keys,position=s,
                          layer=LAYERS[d],selected=selected,alternative=other,
                          files=[sample[c,f,d]['file'] for c,f in s])
            if details:
                rows.append(record)
            if not other:
                continue
            alt = coverage(other)
            for k,v in alt.items():
                counts['alternative_'+k] += v
                counts['both_'+k] += v and selected[k]
            pitch['alternative'] += 1
            pitch['both_direct'] += selected['direct'] and alt['direct']
            counts['open_over_stopped'] += any(f==0 for c,f in s) and all(f for c,f in other)
            counts['lower_fret_total'] += sum(f for c,f in s)<sum(f for c,f in other)
            elapsed = g['at']-grips[j-1]['at'] if j else 1.
            def first(x):
                return sum(w*z for w,z in zip(FIRST['viol'],first_features(prev,x,elapsed),strict=True))
            def fitted(x):
                return utility(weights,prev,x,elapsed,kind='viol')
            # Equal pitch tuples have identical harmony rewards.
            counts['fitted_disagrees'] += fitted(s)<fitted(other)-1e-8
            counts['first_disagrees'] += first(s)<first(other)-1e-8
            counts['first_tie'] += abs(first(s)-first(other))<1e-8
            counts['fitted_tie'] += abs(fitted(s)-fitted(other))<1e-8
            bend = max(abs(1200*log2(sample[c,f,d]['hz']/sample[u,v,d]['hz']))
                       for (c,f),(u,v) in zip(s,other,strict=True))
            observed['alternative_cents'].append(bend)
            counts['same_hz'] += bend<.001
            record.update(other_coverage=alt,cents=round(bend,3),
                          other_files=[sample[c,f,d]['file'] for c,f in other],
                          score_gap=round(fitted(s)-fitted(other),3))
            if not selected['direct'] or not alt['direct']:
                continue
            piece['paired'] += 1
            counts['paired_same_hz'] += bend<.001
            exact = selected['exact'] and alt['exact']
            counts['paired_same_hz_exact'] += bend<.001 and exact
            assert record['files']!=record['other_files']
            # Compare local motion, leaving the immediate neighbors unchanged.
            def path(x):
                return change(prev,x)+change(x,nxt)
            def shift(x):
                return 1000*(hand_release('viol',prev,x)+hand_release('viol',x,nxt))
            delta = path(s)-path(other)
            counts['paired_less_crossing'] += delta>0
            counts['paired_equal_crossing'] += delta==0
            counts['paired_more_crossing'] += delta<0
            counts['paired_less_hand_time'] += shift(s)>shift(other)
            counts['paired_extra_hand_time'] += shift(s)<shift(other)
            record.update(crossing_saved=delta,extra_hand_ms=round(shift(other)-shift(s),2))
            if delta>0 and prev and nxt and prev!=s and nxt!=s and path(other)==0:
                counts['paired_remove_excursion'] += 1
                counts['excursion_exact'] += exact and bend<.001
                assert len(prev)==len(nxt)==len(s)==1
                frets = [prev[0][1],other[0][1],nxt[0][1]]
                anchor = max(1,max(frets)-3)
                fits = all(not f or f>=anchor for f in frets)
                examples.append(dict(record,previous=prev,following=nxt,frets=frets,
                                     frame=anchor if fits else None,
                                     delay_ms=replay_excursion(score,result,j,other),
                                     keys3=[grips[j-1]['pitches'][0],keys[0],grips[j+1]['pitches'][0]],
                                     prior_mm=round(grips[j-1]['neck_m']*1000,2),
                                     duration_ms=round(1000*(grips[j+1]['at']-g['at']),2)))
    report = dict(seed=seed,manifest=digest,positions=groups,attacks=outgoing,transitions=steps,frames=frames,
                  distributions={k:distribution(v) for k,v in observed.items()},examples=examples,
                  pieces=by_piece,keys=by_pitch)
    if details:
        report['grips'] = rows
    return report


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed',type=int,default=71102)
    parser.add_argument('--details',action='store_true',help='Include a row for every projected grip')
    args = parser.parse_args()
    print(json.dumps(audit(args.seed,args.details),indent=2,ensure_ascii=False))
