"""Check the exact local hand checkpoint, extended with --preview for matched native takes."""
import json
from fractions import Fraction
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from hands import (TUNINGS, FEATURES, fingering, fret_mm, hand_release,
                   pitches, plan_register, positions, reachable, register,
                   shapes, utility)


def geometry():
    kind = 'viol'
    assert set(TUNINGS)=={kind}
    assert abs(fret_mm(kind,1)-39.433)<.001 and abs(fret_mm(kind,4)-136.)<.001
    assert fret_mm(kind,0)==0
    assert all(fret_mm(kind,f+1)>fret_mm(kind,f) for f in range(7))
    assert reachable(kind,((3,1),(2,4)))
    assert not reachable(kind,((3,1),(2,5)))
    assert not reachable(kind,((3,1),(3,1)))
    assert not reachable(kind,((2,1),(3,1)))
    assert not reachable(kind,((7,1),))
    assert not reachable(kind,((2,8),))
    assert not reachable(kind,((0,0),))
    assert hand_release(kind,((2,3),),((2,3),))==0
    assert hand_release(kind,((2,3),),((2,0),))==0
    assert hand_release(kind,((2,3),),((1,3),))>.01
    assert hand_release(kind,(),((1,3),))==0
    for p in range(35,65):
        q = register(kind,p)
        assert p%12==q%12 and shapes(kind,q,())
    for c,base in enumerate(TUNINGS[kind],1):
        for f in range(8):
            assert ((c,f),) in shapes(kind,base+f,())
    assert not reachable(kind,((6,1),(4,0)))
    assert not reachable(kind,((6,0),(5,0),(4,0)))
    assert .066<hand_release(kind,((5,7),),((4,4),))<.069
    assert pitches(kind,((6,5),))==pitches(kind,((5,0),))==[43]


def contours():
    for kind in TUNINGS:
        assert plan_register(kind,())=={}
        natural = [m for m in range(31,70) if any(positions(kind,m))]
        assert plan_register(kind,natural)=={m:m for m in natural}
        for seq in ([45,44,40],[50,45,47,42,43,38,43,45],[36,37,38],list(range(35,65))):
            keys = plan_register(kind,seq)
            assert keys==plan_register(kind,seq[::-1])
            assert keys==plan_register(kind,list(seq))
            assert all(p%12==q%12 and any(positions(kind,q)) for p,q in keys.items())
            if len(seq)<20:
                assert len({q-p for p,q in keys.items()})==1


def checkpoint():
    import fit_hands as fit
    model = json.loads((HERE/'hands.json').read_text())
    assert tuple(model['features'])==FEATURES
    for kind in TUNINGS:
        row = model[kind]
        w = row['weights']
        assert min(row['varying_comparisons'])>0 and row['overlapping_chords']>0
        seen,grips,held,loss = set(),set(),0,[]
        for bass,prev,chords,t,x,cost in fit.studies(kind):
            grips.update(chords)
            assert reachable(kind,prev)
            if bass%12 not in fit.HELD:
                assert pitches(kind,prev)[0]%12 not in fit.HELD
                continue
            held += 1
            a = max(range(len(chords)),key=lambda j:utility(w,prev,chords[j],t,kind))
            assert abs((x@w).max()-utility(w,prev,chords[a],t,kind))<1.e-8
            loss.append(cost[a]-cost.min())
            seen.add(bass%12)
        assert seen==fit.HELD and held==row['held']
        for grip in grips:
            assert reachable(kind,grip)
            assert len(grip)==1 or len(grip)==2 and grip[0][0]-grip[1][0]==1
            fingers = [i for i in fingering(grip) if i]
            assert len(fingers)==len(set(fingers)) and all(1<=i<=4 for i in fingers)
        checks = row['checks']
        assert round(sum(loss)/len(loss),4)==checks['fitted']['regret']
        assert all(checks['fitted']['regret']<checks[c]['regret'] for c in ('first','static'))
        print(kind,len(grips),'distinct grips,',held,'held decisions, mean loss',checks['fitted']['regret'])


def catalog():
    # Use the same local address and notation converters as the practice preview.
    root = HERE.parents[1]
    script = """
      import { resolve } from 'node:path';
      import { pathToFileURL } from 'node:url';
      import { PRESETS } from './dev/practice/presets.js';
      const site = process.env.CONTINUONET_SITE || '../cbassuarez.github.io';
      const lab = pathToFileURL(resolve(site,'public/labs/continuonet')+'/');
      const { open } = await import(new URL('address.js',lab));
      const { forPlayer } = await import(new URL('music.js',lab));
      console.log(JSON.stringify(Object.values(PRESETS).flat().map(p => [
        p.name, p.k, p.m, forPlayer(open(new URLSearchParams({...p,n:p.n??0}))).text
      ])));
    """
    raw = json.loads(subprocess.check_output(['node','--input-type=module','-e',script],cwd=root))
    import figures
    for kind in TUNINGS:
        slots,before,after = 0,[],[]
        for name,key,meter,text in raw:
            score = figures.read(text,key,float(Fraction(meter))*4)['slots']
            slots += len(score)
            plan = plan_register(kind,[s.b for s in score])
            for s,t in zip(score,score[1:]):
                if 0<abs(s.b-t.b)<=2:
                    if abs(register(kind,s.b)-register(kind,t.b))>=10:
                        before.append((name,s.event))
                    if abs(plan[s.b]-plan[t.b])>=10:
                        after.append((name,s.event))
        assert len(after)<=len(before)
        print(kind,len(raw),'pieces,',slots,'slots, octave spikes on steps',before,'to',after)


def preview(all_forms=False):
    # Same keyboard draw, register plan, admissible grips and gesture scheduler.
    import fit_hands as fit
    dev = HERE.parents[1]/'dev'/'practice'
    sys.path.insert(0,str(dev))
    from form_test import bridge
    cases = json.loads(subprocess.check_output(['node',dev/'form_test.mjs'],cwd=dev.parents[1]))
    api = bridge('viol')
    import string_player as player
    # Isolate the two hand rankings from any subsequent course response.
    player.RESPONSE = False
    catalog()

    def old(weights,prev,shape,seconds,kind):
        return sum(a*b for a,b in zip(fit.FIRST[kind],fit.first_features(prev,shape,seconds)))

    for name in cases if all_forms else ('Corrente','Allemanda'):
        score = dict(cases[name],seed=71102,instrument='harpsichord')
        keyboard = api['realize'](json.dumps(score))
        assert 'error' not in json.loads(keyboard), (name,json.loads(keyboard).get('error'))

        def frozen(request):
            assert json.loads(request)==score
            return keyboard

        for kind in TUNINGS:
            config = json.dumps(dict(score,instrument=kind))
            candidate = json.loads(player.realize(config,frozen))
            saved = player.utility
            try:
                player.utility = old
                first = json.loads(player.realize(config,frozen))
            finally:
                player.utility = saved
            assert 'error' not in candidate and 'error' not in first,(candidate.get('error'),first.get('error'))
            a,b = first['trace'],candidate['trace']
            assert a['proposalSHA256']==b['proposalSHA256'] and first['bass']==candidate['bass']
            assert all(reachable(kind,g['shape']) for g in b['grips'])
            changes = [(g['event'],g['shape'],h['shape']) for g,h in zip(a['grips'],b['grips'],strict=True)
                       if g['shape']!=h['shape']]
            if name=='Allemanda':
                assert changes==[(89,[[5,2]],[[5,2],[4,4]])] and first['notes']!=candidate['notes']
            elif name in ('Corrente','Gavotta'):
                # The restored A pickup and separate ornament draws leave
                # Gavotta without the earlier alternative double stop.
                assert not changes and first['notes']==candidate['notes']
            print(name,kind,'changed',len(changes),'of',len(b['grips']),'first',changes[:1],
                  'schedule hashes',first['sha256'][:10],candidate['sha256'][:10],flush=True)


if __name__=='__main__':
    geometry()
    contours()
    checkpoint()
    if '--preview' in sys.argv or '--forms' in sys.argv:
        preview('--forms' in sys.argv)
