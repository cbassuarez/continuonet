"""Check a bow finishing on just its lower course.

Run .venv/bin/python -IB dev/practice/second_exit_test.py from the checkout.
"""
from copy import deepcopy
from itertools import product
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'pretrain/instrument_practice'))
from hands import fingering, hand_release, pitches
from second_course import Plan
from viol_gesture import HAIR, TURN, play, rest

PAIRS = (((6,0),(5,2)), ((6,2),(5,0)), ((4,0),(3,0)), ((3,5),(2,7)))


def support(key,on,off):
    # Deliberately support at an octave, with an unrelated pitch at other times.
    return Plan({},[[key+12,on,off,0],[key+1,0.,off+4.,0]])


class UpperExit(unittest.TestCase):
    def test_real_overlap(self):
        # Late entries and early releases have to overlap the specific
        # upper stroke for 30 ms. Total source note length does not suffice.
        for base in (0.,7.237,120.):
            a,b=base+.6,base+.9
            for start,end,ok in ((base,a,False),(base,a+.029,False),(base,a+.030,True),
                                 (b-.030,b+.2,True),(b-.029,b+.2,False),(b,b+.2,False)):
                self.assertEqual(support(45,start,end).supported(45,a,b),ok)

    def check_exit(self,pair,span,connected,incoming):
        start=7.237
        before=deepcopy(incoming)
        low,high=pitches('viol',pair)
        def schedule(lift,plan=None):
            return play(pair,start,span,incoming,connected=connected,strong=True,lift=lift,
                        allow_return=plan.supported if plan else None)
        # A lift changes release planning even before its feasibility is
        # known. Find the last real shared stroke under that damping policy.
        raw,_,_=schedule((start,start))
        on=raw[-1][1]
        duration=min(n[2] for n in raw[-2:])-on
        self.assertGreater(duration,.3)
        leave,back=on+.35*duration,on+.65*duration
        window=(leave,back)
        original=schedule(window)
        self.assertTrue(original[1]['division'])
        self.assertEqual(schedule(window,support(high,back,back+.030)),original)
        plan=support(high,start,back+.029)
        notes,info,hand=schedule(window,plan)
        self.assertEqual(incoming,before)
        self.assertEqual(notes,original[0][:-1])
        self.assertEqual(notes[-1][:3],[high,on,leave])
        self.assertEqual(notes[-2][0],low)
        self.assertTrue(hand['singleExit'])
        self.assertFalse(info['division'])
        self.assertEqual(info['upperExit'],leave)
        self.assertEqual(info['contacts'],original[1]['contacts'])
        self.assertEqual(info['strokes'][:-1],original[1]['strokes'][:-1])
        self.assertEqual(hand['shape'],[list(g) for g in pair])
        self.assertEqual(tuple(c['finger'] for c in info['contacts']),fingering(pair))
        for name in ('neck','span','direction','speed','run'):
            self.assertEqual(hand[name],original[2][name])
        final=info['strokes'][-1]
        self.assertEqual(final['off'],notes[-2][2])
        self.assertAlmostEqual(final['off']+hand['idle'],start+span)
        self.assertAlmostEqual(hand['idle'],info['contacts'][0]['damp_s'])
        self.assertEqual(hand['pos'],final['position'][1])
        for k,s in enumerate(info['strokes']):
            p,q=s['position']
            self.assertTrue(0<=min(p,q)<=max(p,q)<=HAIR)
            self.assertAlmostEqual(q-p,(s['off']-s['on'])*s['direction']*s['speed_m_s'])
            if k:
                prev=info['strokes'][k-1]
                self.assertEqual(prev['position'][1],p)
                self.assertEqual(s['direction'],-prev['direction'])
                self.assertAlmostEqual(s['on']-prev['off'],TURN)
        return hand

    def test_both_fingers_but_one_bow_course(self):
        crossing=play(((1,4),),0.,.5,connected=True)[2]
        for pair,span,connected,previous in product(PAIRS,(1.,4.04,8.,16.),(False,True),(None,crossing)):
            with self.subTest(pair=pair,span=span,connected=connected,crossed=bool(previous)):
                hand=self.check_exit(pair,span,connected,previous)
                self.check_continuation(hand,pair)

    def check_continuation(self,hand,pair):
        snapshot=deepcopy(hand)
        for nxt,pause in product((pair[:1],pair,((1,0),),((6,0),),((2,4),)),(0.,.012,.48)):
            # Restore just the transport state, on a new local clock.
            state=rest(json.loads(json.dumps(hand,allow_nan=False)),pause)
            saved=deepcopy(state)
            notes,info,after=play(nxt,0.,.45,state,connected=True)
            self.assertEqual(state,saved)
            self.assertFalse(info['slur'] or after.get('singleExit'))
            self.assertFalse(notes[0][3]&64)
            # The bow starts on the bass. The stopped hand still contains
            # the entire previous shape for the finger-transfer check.
            cross=.016*abs(pair[0][0]-sum(c for c,f in nxt)/len(nxt))
            self.assertAlmostEqual(info['crossing_s'],cross)
            self.assertAlmostEqual(notes[0][1],info['delay_s'])
            self.assertGreaterEqual(state['idle']+notes[0][1]+1e-9,
                                    max(cross,TURN,hand_release('viol',pair,nxt)))
            if nxt in (pair,((1,0),),((6,0),)):
                self.assertAlmostEqual(notes[0][1],max(0.,max(cross,TURN)-state['idle']))
            if pause<.14:
                self.assertEqual(info['strokes'][0]['position'][0],hand['pos'])
        self.assertEqual(hand,snapshot)

    def test_no_lift_or_infeasible_lift(self):
        def unexpected(*args):
            self.fail('Cannot request support for an impossible return')
        for grip in (PAIRS[0], PAIRS[0][:1]):
            for lift in (None,(.17,.19),(.9,.98)):
                ordinary=play(grip,0.,1.,lift=lift)
                self.assertEqual(play(grip,0.,1.,lift=lift,allow_return=unexpected),ordinary)
                self.assertNotIn('singleExit',ordinary[2])

    def test_supported_only_during_gap(self):
        pair=PAIRS[0]
        plan=support(45,.58,.66)
        group,info,hand=play(pair,0.,1.,connected=True,lift=(.5,.75),allow_return=plan.supported)
        self.assertTrue(hand['singleExit'])
        self.assertEqual(info['upperExit'],.5)
        self.assertFalse(plan.voiced(pair,group))
        self.assertFalse(support(45,.471,.65).voiced(pair,group))
        self.assertTrue(support(45,.470,.65).voiced(pair,group))
        # Also reject a nominally occupied pitch that has expired by the
        # time the moving bow can cross onto both strings.
        prior=play(((1,0),),0.,.6,connected=True)[2]
        crossing=play(pair,.6,.9,prior,connected=True)[0]
        self.assertAlmostEqual(crossing[1][1],.663)
        self.assertFalse(support(45,.6,.63).voiced(pair,crossing))

    def test_reversal_after_unsupported_lift(self):
        # The first bow cannot finish on a single course and then resume
        # both courses on the next stroke without an authorized rejoin.
        pair=PAIRS[0]
        plain=play(pair,0.,8.,connected=True)
        self.assertGreater(len(plain[1]['strokes']),1)
        window=(.50,.75)
        allowed=play(pair,0.,8.,connected=True,lift=window,
                     allow_return=support(45,0.,1.).supported)
        self.assertTrue(allowed[1]['division'])
        denied=play(pair,0.,8.,connected=True,lift=window,
                    allow_return=support(45,0.,.5).supported)
        self.assertEqual(denied,plain)


if __name__=='__main__':unittest.main()
