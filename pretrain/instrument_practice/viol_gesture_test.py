"""Physical and wire-level checks on emitted bass-viol contacts."""
import json
from math import isclose
from random import Random
from unittest import TestCase, main

from hands import fret_mm, hand_release, pitches, shapes
from viol_gesture import HAIR, SCALE, TURN, play, quick_return, rest


class Contacts(TestCase):
    def check_stroke(self, shape, start, span, state=None, **opts):
        notes, info, next_state = play(shape, start, span, state, **opts)
        self.assertEqual(json.loads(json.dumps(next_state, allow_nan=False)), next_state)
        strokes = info['strokes']
        self.assertGreater(len(strokes), 0)
        self.assertTrue(notes)
        self.assertEqual(notes, sorted(notes, key=lambda n: (n[1],n[0])))
        keys = pitches('viol', shape)
        for m, on, off, tag in notes:
            self.assertTrue(start <= on < off <= start+span)
            self.assertGreater(off-on, .01)
            self.assertTrue(type(tag) is int and 0 <= tag < 256)
            course, fret = shape[keys.index(m)]
            self.assertEqual((tag >> 1) & 7, course)
            self.assertEqual(tag >> 7, int(fret == 0))
            sounding = [s for s in strokes if s['on'] <= on and s['off']+1e-8 >= off]
            self.assertEqual(len(sounding), 1)
            self.assertEqual(tag & 1, int(sounding[0]['direction'] < 0))
            self.assertEqual((tag >> 4) & 3, sounding[0]['dynamic'])
        for i, stroke in enumerate(strokes):
            a, b = stroke['position']
            self.assertTrue(0 <= a <= HAIR and 0 <= b <= HAIR)
            self.assertTrue(.11 <= stroke['speed_m_s'] <= .34)
            travel = (stroke['off']-stroke['on'])*stroke['speed_m_s']
            self.assertAlmostEqual(b-a, stroke['direction']*travel)
            if i:
                prev = strokes[i-1]
                self.assertAlmostEqual(prev['position'][1], a)
                self.assertAlmostEqual(stroke['on']-prev['off'], TURN)
                self.assertEqual(stroke['direction'], -prev['direction'])
        self.assertAlmostEqual(strokes[-1]['position'][1], next_state['pos'])
        self.assertAlmostEqual(max(n[2] for n in notes)+next_state['idle'], start+span)
        return notes, info, next_state

    def test_unison_has_two_paths(self):
        a, open_info, _ = self.check_stroke(((5,0),), 0., 1.)
        b, stop_info, _ = self.check_stroke(((6,5),), 0., 1.)
        self.assertEqual(a[0][0], b[0][0])
        self.assertNotEqual(a[0][3], b[0][3])
        self.assertGreater(a[0][2], b[0][2])
        left = open_info['contacts'][0]
        self.assertEqual((left['length_m'], left['stop_n'], left['finger']), (SCALE, 0., 0))
        pressed = stop_info['contacts'][0]
        self.assertAlmostEqual(SCALE-pressed['length_m'],fret_mm('viol',5)/1000)
        self.assertLess(pressed['length_m'], SCALE)
        self.assertGreater(pressed['stop_n'], 0.)

    def test_finger_transport(self):
        old, new = ((6,1),), ((5,7),)
        _, _, state = play(old,0.,.4,connected=True)
        _, info, _ = self.check_stroke(new,0.,.45,state,connected=True)
        self.assertGreaterEqual(info['delay_s']+state['idle']+1e-9,hand_release('viol',old,new))
        self.assertFalse(info['slur'])

    def test_only_adjacent_reachable(self):
        for grip in [(), ((6,1),(4,0)), ((6,1),(5,7)), ((6,0),(5,0),(4,0)),
                     ((2,2),(2,2)), ((1,8),), ((7,0),), ((1,-1),)]:
            with self.assertRaises(ValueError):
                play(grip,0.,1.)
        self.check_stroke(((6,1),(5,4)), 0., 1.)

    def test_slur_and_recovery(self):
        _, a, state = self.check_stroke(((6,0),), 0., .4, connected=True, strong=True)
        b, info, state = self.check_stroke(((6,2),), .4, .4, state, connected=True)
        self.assertTrue(info['slur'] and b[0][3]&64)
        self.assertEqual(info['bow'], a['bow'])
        self.assertGreater((info['strokes'][0]['position'][0]-a['strokes'][0]['position'][1])*a['bow'],0)
        repeated, repeat, _ = self.check_stroke(((6,2),), .8,.4, state, connected=True)
        self.assertFalse(repeat['slur'] or repeated[0][3]&64)
        _, crossed, _ = self.check_stroke(((1,0),), .8,.4,state, connected=True)
        self.assertGreater(crossed['delay_s'],.03)
        _, reset, _ = self.check_stroke(((1,0),), 0., .4,rest(state,1.), connected=True)
        self.assertFalse(reset['slur'])
        self.assertEqual(reset['delay_s'],0.)
        self.assertEqual(reset['strokes'][0]['position'][0],0.)
        with self.assertRaises(ValueError):
            play(((1,0),), 0.,.03,state)
        with self.assertRaises(ValueError):
            rest(state,-1)

    def test_division_and_rebow(self):
        shape = ((6,0),(5,1))
        notes, info, _ = self.check_stroke(shape, 2.,2.,lift=(3.,3.5))
        self.assertTrue(info['division'])
        self.assertEqual(len([n for n in notes if n[0]==38]),1)
        self.assertEqual([n[1:3] for n in notes if n[0]==44][0],[2.,3.])
        self.assertEqual(notes[-1][1],3.5)
        self.assertTrue(notes[-1][-1]&64)
        _, missed, _ = self.check_stroke(shape,2.,2.,lift=(3.97,3.99))
        self.assertFalse(missed['division'])
        long, info, _ = self.check_stroke(shape,0.,16.,connected=True)
        self.assertGreater(len(info['strokes']),2)
        self.assertEqual(len(long),2*len(info['strokes']))
        self.assertFalse(any(n[3]&64 for n in long))

    def test_hair_end_and_refused_crossing(self):
        # The default reversal has just 0.05 mm of hair left. The player
        # has to rearticulate in the previous direction, without teleporting.
        _, _, state = play(((6,0),),0.,.33,connected=True)
        state.update(pos=HAIR-.00005,direction=-1)
        notes, info, _ = self.check_stroke(((6,0),),0.,.15,state)
        self.assertEqual(len(notes),1)
        self.assertEqual(info['bow'],-1)
        self.assertFalse(info['slur'])
        self.assertEqual(info['strokes'][0]['position'][0],state['pos'])
        self.assertGreaterEqual(info['delay_s'] + state['idle'], TURN)

        # Lifting the upper course through a bow reversal is not a single
        # continuous-bow division. Preserve both members of the original grip.
        shape = ((6,0),(5,1))
        _, plan, _ = play(shape,0.,8.,connected=True)
        turn = plan['strokes'][0]['off']
        notes, plan, _ = self.check_stroke(shape,0.,8.,connected=True,lift=(turn-.2,turn+.2))
        self.assertFalse(plan['division'])
        self.assertEqual(len(notes),2*len(plan['strokes']))
        self.assertFalse(any(note[3] & 64 for note in notes))

    def test_bounded_slur_and_state(self):
        state = None
        slurs = []
        for fret in (0,1,2,3):
            notes, info, state = self.check_stroke(((5,fret),),0.,.3,state,connected=True)
            slurs.append(info['slur'])
            self.assertEqual(bool(notes[0][3]&64),info['slur'])
        self.assertEqual(slurs,[False,True,True,False])
        for pos in (-.1,HAIR+.01,float('nan')):
            with self.assertRaises(ValueError):
                play(((5,0),),0.,1.,dict(state,pos=pos))

    def test_divided_stroke_keeps_its_contact_and_budget(self):
        for fret, step in ((0,4),(1,3),(4,-4)):
            notes, info, hand = self.check_stroke(((4,fret),),0.,1.5)
            end = hand['pos']
            key = notes[0][0]
            move = quick_return(notes,info,hand,(.65,1.15),{(key+step)%12})
            self.assertEqual([n[0] for n in notes],[key,key+step,key])
            self.assertEqual(move['pitch'],key+step)
            self.assertEqual(move['contact']['fret'],fret+step)
            self.assertTrue(all((n[3]>>1&7)==4 for n in notes))
            self.assertEqual([bool(n[3]&128) for n in notes],[fret==0,fret+step==0,fret==0])
            self.assertTrue(notes[0][2]<notes[1][1]<notes[1][2]<notes[2][1])
            self.assertEqual(len(info['strokes']),1)
            self.assertEqual(end,hand['pos'])
            self.assertEqual(hand['run'],3)
            self.assertEqual(hand['shape'],[[4,fret]])

    def test_refused_division_is_inert(self):
        for shape, window, harmony in [
            (((4,0),),(.6,1.1),{7}),
            (((4,0),),(.6,1.4),{4}),
            (((4,0),),(.6,.64),{4}),
            (((4,5),),(.6,1.1),{1}),
            (((4,0),(3,0)),(.6,1.1),{4}),
        ]:
            trial = self.check_stroke(shape,0.,1.5)
            original = json.dumps(trial)
            self.assertIsNone(quick_return(*trial,window,harmony))
            self.assertEqual(original,json.dumps(trial))

    def test_cut_is_equivalent(self):
        _, _, state = play(((5,0),),0.,.36,connected=True)
        whole, _, a = play(((5,1),),.36,.31,state,connected=True)
        chunk, _, b = play(((5,1),),0.,.31,json.loads(json.dumps(state)),connected=True)
        self.assertEqual(a['direction'],b['direction'])
        self.assertAlmostEqual(a['pos'],b['pos'])
        self.assertEqual(whole[0][3],chunk[0][3])
        for x, y in zip(whole[0][1:3],chunk[0][1:3]):
            self.assertTrue(isclose(x-.36,y,abs_tol=1e-8))

    def test_all_reachable_shapes_and_stream(self):
        grips = sorted({shape for m in range(38,70)
                        for hi in [()]+[(n,) for n in range(m+1,70)]
                        for shape in shapes('viol',m,hi)})
        for shape in grips:
            self.check_stroke(shape,0.,.45)
        rng = Random(907)
        state = None
        layers = set()
        for i in range(1800):
            span = rng.choice([.15,.25,.5,.67,1.,2.8,4.,8.,16.])
            if i % 11 == 0:
                state = rest(state, .28)
            notes, _, state = self.check_stroke(rng.choice(grips),0.,span,state,
                                                 connected=bool(i%2), strong=i%4==0)
            layers.update(n[3]>>4 & 3 for n in notes)
        self.assertEqual(layers,{0,1,2})


if __name__ == '__main__':
    main()
