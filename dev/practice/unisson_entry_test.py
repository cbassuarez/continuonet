"""Preparation before a stopped/open D4 on the viol.

Run .venv/bin/python -IB dev/practice/unisson_entry_test.py from the checkout.
All positions, sounds and clocks here are synthetic mechanical cases.
"""
from copy import deepcopy
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'pretrain/instrument_practice'))
import unisson
from hands import fret_mm
from viol_gesture import HAIR, TURN, play, quick_return, rest

HIGH = ((2,7),)
OPEN = ((2,0),)
PAIR = ((2,5),(1,0))


def stroke(grip,start,span,hand=None,**kwargs):
    return play(grip,start,span,hand,connected=True,strong=True,**kwargs)


class Entry(unittest.TestCase):
    def setUp(self):
        self.high = stroke(HIGH,0.,1.)[2]
        self.notes,self.info,self.lead = stroke(OPEN,1.,1.,self.high)
        self.assertEqual(self.high['neck'],self.lead['neck'])
        self.assertAlmostEqual(self.high['neck'],fret_mm('viol',4)/1000)
        self.assertAlmostEqual(self.notes[0][2],2.-self.lead['idle'])

    def test_invalid_preparation(self):
        for duration in (-1e-10,float('nan'),float('-inf'),float('inf')):
            with self.assertRaisesRegex(ValueError,'preparation'):
                stroke(PAIR,2.,1.,self.lead,prepare_s=duration)

    def test_default_and_ineligible(self):
        # Include an open double with a retained high position, a stopped
        # double and a stopped hand whose bow finished on one string.
        both_open = stroke(((2,0),(1,0)),1.,1.,self.high)[2]
        double = ((2,7),(1,5))
        stopped = stroke(double,1.,1.,self.high)[2]
        exited = stroke(double,1.,1.,self.high,lift=(1.4,1.6),
                        allow_return=lambda *args:False)[2]
        self.assertTrue(exited['singleExit'])
        for prior in (None,self.high,both_open,stopped,exited,self.lead):
            for target in (PAIR,PAIR[:1],PAIR[1:]):
                original = stroke(target,2.,.5,prior)
                self.assertEqual(stroke(target,2.,.5,prior,prepare_s=0.),original)
                if prior is not self.lead or target!=PAIR:
                    self.assertEqual(stroke(target,2.,.5,prior,prepare_s=.5),original)

    def test_seating_survives_shift_credit(self):
        # A3 is still sounding on course 2. Only the shift to the new
        # frame can be advanced. The finger must still stop this string.
        _,reference,_ = stroke(PAIR,2.,.5,self.lead)
        pressure = reference['contacts'][0]['stop_n']
        press = .006+.007*pressure
        shift = (fret_mm('viol',4)-fret_mm('viol',2))/1650.
        self.assertAlmostEqual(press,.013473539,places=8)
        self.assertAlmostEqual(reference['delay_s'],.043388987,places=8)
        for credit in (0.,.005,.020,.027,.028,.040,.5):
            _,info,_ = stroke(PAIR,2.,.5,self.lead,prepare_s=credit)
            required = max(TURN,press+max(0.,shift-credit))
            self.assertAlmostEqual(info['delay_s']+self.lead['idle'],required)
            self.assertAlmostEqual(info['crossing_s'],.008)
        # Crossings still impose an independent minimum.
        distant = stroke(((6,0),),1.,1.,self.high)[2]
        far = stroke(PAIR,2.,.5,distant)
        self.assertAlmostEqual(far[1]['delay_s'],.063)
        self.assertEqual(stroke(PAIR,2.,.5,distant,prepare_s=1.),far)

    def test_only_free_time(self):
        def previous(shape,notes,info,_):
            return dict(info,shape=shape,until=notes[-1][2])
        far = stroke(((6,7),),0.,.5)[2]
        for span in (.4,8.):
            issued = previous(OPEN,*stroke(OPEN,.5,span,far))
            s = issued['strokes'][-1]
            self.assertGreater(s['on'],.5)
            self.assertAlmostEqual(unisson.free_time(issued),s['off']-s['on'])
            self.assertAlmostEqual(unisson.free_time(dict(issued,until=s['on']+.013)),.013)
            self.assertEqual(unisson.free_time(dict(issued,until=s['on']-.01)),0.)
        for grip in (HIGH,PAIR,((2,0),(1,0))):
            self.assertEqual(unisson.free_time(previous(grip,*stroke(grip,0.,.5))),0.)
        near = stroke(((2,2),),0.,.5)[2]
        slurred = previous(OPEN,*play(OPEN,.5,.4,near,connected=True))
        self.assertTrue(slurred['slur'])
        self.assertEqual(unisson.free_time(slurred),0.)
        interrupted = stroke(OPEN,.5,1.)
        self.assertTrue(quick_return(*interrupted,(.8,1.2),{0}))
        self.assertEqual(unisson.free_time(previous(OPEN,*interrupted)),0.)

    def test_clipped_credit_and_minimum_contact(self):
        short = stroke(OPEN,1.2,.024,rest(self.high,.2))[2]
        capped = stroke(PAIR,1.224,.5,short,prepare_s=short['span'])
        self.assertEqual(stroke(PAIR,1.224,.5,short,prepare_s=1.),capped)
        self.assertGreater(capped[1]['delay_s']+short['idle'],TURN)
        # Full preparation recovers some very short entries. The normal
        # contact floor still applies once angular motion has been paid.
        with self.assertRaisesRegex(ValueError,'insufficient time'):
            stroke(PAIR,2.,.0625,self.lead)
        boundary = (.010+TURN-self.lead['idle'])/.8
        with self.assertRaisesRegex(ValueError,'insufficient time'):
            stroke(PAIR,2.,boundary-1e-6,self.lead,prepare_s=.1)
        for span in (boundary+1e-6,.0625):
            group,_,_ = stroke(PAIR,2.,span,self.lead,prepare_s=.1)
            self.assertTrue(all(off-on>.010 for _,on,off,_ in group))

    def test_conservative_and_prepared_receipts(self):
        prior = json.loads(json.dumps(self.lead,allow_nan=False))
        original = deepcopy(prior)
        baseline,control,old = stroke(PAIR,2.,.5,prior)
        played,info,after = stroke(PAIR,2.,.5,prior,prepare_s=.1)
        self.assertEqual(prior,original)
        self.assertEqual(old['shape'],after['shape'])
        self.assertEqual(after['shape'],[[2,5],[1,0]])
        self.assertEqual(info['contacts'],control['contacts'])
        self.assertAlmostEqual(after['neck'],fret_mm('viol',2)/1000)
        self.assertEqual(old['neck'],after['neck'])
        self.assertAlmostEqual(info['delay_s'],.016)
        self.assertTrue(all(n[1]==2.+info['delay_s'] for n in played))
        self.assertEqual([n[0] for n in played],[62,62])
        self.assertEqual([(n[3]>>1)&7 for n in played],[2,1])
        self.assertEqual([n[2] for n in baseline],[n[2] for n in played])
        self.assertLess(played[0][2],played[1][2])
        self.assertAlmostEqual(played[1][2]+after['idle'],2.5)
        self.assertLess(played[0][1],baseline[0][1])
        self.assertFalse(info['slur'] or info['division'])
        # The extra sounding time must consume hair on the actual path.
        for hand,bow in ((old,control),(after,info)):
            s, = bow['strokes']
            p,q = s['position']
            self.assertEqual(p,prior['pos'])
            self.assertEqual(q,hand['pos'])
            self.assertTrue(0<=q<=HAIR)
            self.assertAlmostEqual(q-p,(s['off']-s['on'])*hand['direction']*hand['speed'])
        self.assertNotEqual(old['pos'],after['pos'])
        restored = json.loads(json.dumps(after,allow_nan=False))
        self.assertEqual(stroke(HIGH,2.5,.5,after),stroke(HIGH,2.5,.5,restored))
        self.assertEqual(restored,after)

    def offer(self,lead,third,span=1.,*,wire=True):
        # The bank is a synthetic identity fixture. Only the hand and the
        # offer path are under test here, independent of acoustic calibration.
        bank = {(62,i):dict(hashes=[str(i)+'a',str(i)+'b'],files=['a','b'],explicit=True)
                for i in range(3)}
        levels = {f'62/{i}':bank[62,i] for i in range(3)}
        notes,info,prior = lead
        start = 1.+prior['span']
        previous = dict(info,at=1.,until=notes[-1][2],shape=prior['shape'],written=57,
                        pitches=[n[0] for n in notes[:len(prior['shape'])]])
        ordinary = stroke(PAIR[1:],start,span,prior)[1]
        args = dict(s=SimpleNamespace(b=62,text='_',d=4,beat=0,part=0),
                    penult=SimpleNamespace(b=57,degrees={3:1}),tonic=2,previous=previous,
                    source=[[61,*third,0],[62,start,start+span,0]],bank=bank,prior=prior,
                    start=start,span=span,connected=True,grip=PAIR[1:],ordinary=ordinary)
        if wire:
            args['previous_notes'] = notes
        saved = deepcopy(args)
        with patch.object(unisson,'levels',return_value=levels):
            result = unisson.offer(**args)
        self.assertEqual(args,saved)
        return result

    def test_cadence_offer(self):
        lead = self.notes,self.info,self.lead
        free = self.notes[0][2]-self.notes[0][1]
        for span in (1.,8.):
            ordinary = stroke(PAIR[1:],2.,span,self.lead)[1]
            with patch.object(unisson,'free_time',return_value=0.):
                self.assertIsNone(self.offer(lead,(1.1,2.),span))
            grip,notes,info,after = self.offer(lead,(1.1,2.),span)
            expected,raw,hand = stroke(PAIR,2.,span,self.lead,prepare_s=free)
            self.assertEqual(grip,PAIR)
            self.assertEqual(after,hand)
            self.assertEqual(info['contacts'],raw['contacts'])
            self.assertAlmostEqual(info['delay_s'],ordinary['delay_s'])
            self.assertAlmostEqual(info['unisson']['available'],free)
            self.assertAlmostEqual(info['unisson']['originalDelay'],ordinary['delay_s'])
            self.assertEqual(len(notes),len(expected))
            self.assertEqual(len(info['strokes']),len(ordinary['strokes']))
            self.assertEqual(len(info['strokes'])>1,span>1.)
            for n,e in zip(notes,expected):
                self.assertEqual(n[:3],e[:3])
                self.assertEqual(n[3]&~48,e[3]&~48)
                self.assertGreaterEqual(n[2]-n[1],.2)

    def test_third_must_coincide_with_a3(self):
        high = stroke(((6,7),),0.,1.)[2]
        lead = stroke(OPEN,1.,1.,high)
        _,on,off,_ = lead[0][0]
        self.assertGreater(on,1.035)
        long = stroke(OPEN,1.,8.,high)
        a,b = long[0][-2:]
        self.assertAlmostEqual(b[1]-a[2],TURN)
        for wire in (False,True):
            # The sole C# is over before the bow even reaches A3.
            self.assertIsNone(self.offer(lead,(1.,1.035),wire=wire))
            for overlap,accept in ((.029,False),(.030,True)):
                for third in ((1.,on+overlap),(off-overlap,2.)):
                    result = self.offer(lead,third,wire=wire)
                    self.assertEqual(result is not None,accept)
            # Include 20 ms on each side of a reversal. Neither contact
            # supports the third continuously for 30 ms.
            self.assertIsNone(self.offer(long,(a[2]-.020,b[1]+.020),wire=wire))
            self.assertIsNotNone(self.offer(long,(b[1],b[1]+.030),wire=wire))

    def test_independent_releases_need_actual_contacts(self):
        # A3 stopped on the E string, with open A alongside it. A bow
        # end is the later of these releases and cannot certify the lower.
        lead=stroke(((3,5),(2,0)),1.,1.,self.high)
        stopped,opened=lead[0]
        self.assertGreater(opened[2],stopped[2])
        self.assertIsNone(self.offer(lead,(opened[2]-.030,opened[2]),wire=False))
        self.assertIsNotNone(self.offer(lead,(opened[2]-.030,opened[2]),wire=True))

    def check_slack(self,lead,third,free):
        # Measure both hands at the actual adjacent contacts. Moving the
        # frame is the only motion permitted before the A3 release.
        group,_,prior = lead
        _,notes,info,after = self.offer(lead,third)
        self.assertAlmostEqual(info['unisson']['available'],free)
        shift = abs(after['neck']-prior['neck'])/1.65
        press = .006+.007*info['contacts'][0]['stop_n']
        slack = notes[0][1]-group[-1][2]
        required = press+max(0.,shift-free)
        self.assertGreaterEqual(slack+1e-9,max(TURN,info['crossing_s'],required))

    def test_actual_preparation_window(self):
        high = stroke(((6,7),),0.,1.)[2]
        # The crossing consumes 43.1 ms. At 83 ms nominal only 30.9 ms
        # of the 38.9 ms shift fit over the open string.
        for duration in (.083,.1,1.,8.):
            lead = stroke(OPEN,1.,duration,high)
            _,on,off,_ = lead[0][-1]
            self.check_slack(lead,(on,off),off-on)
        # A stopped excursion during the final stroke invalidates all
        # its advance preparation, even if the host course is open again.
        first = stroke(((6,2),),0.,1.)[2]
        lead = stroke(OPEN,1.,8.,first)
        end = lead[0][-1][2]
        receipt = quick_return(*lead,(end-.5,end-.1),{0})
        self.assertTrue(receipt)
        lead[1]['division'] = receipt
        home,away,back = lead[0][-3:]
        self.assertEqual([home[0],away[0],back[0]],[57,60,57])
        self.assertIsNone(self.offer(lead,(away[1],away[2])))
        self.assertIsNone(self.offer(lead,(back[1],back[2]),wire=False))
        self.check_slack(lead,(back[1],back[2]),0.)


if __name__=='__main__':
    unittest.main()
