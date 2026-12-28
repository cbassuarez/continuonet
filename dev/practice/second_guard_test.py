"""Synthetic R120 viol choices. Run .venv/bin/python -IB dev/practice/second_guard_test.py."""
from collections import Counter
from contextlib import chdir
from copy import deepcopy
from itertools import product
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[2]
STUDY = ROOT/'pretrain/instrument_practice'
PLAYER = ROOT/'local/round120/player-4f134d4cd3f6'
sys.path[:0] = [str(STUDY),str(PLAYER)]
with chdir(PLAYER):
    import string_player
from hands import pitches, reachable, shapes
from second_guard import reroute
from viol_gesture import play

DEADLINE = 'Viol: insufficient time for string or hand change'


def choose(bass, intervals=(4,7), previous=(), rich=True):
    tones = tuple((bass+n)%12 for n in (0,*intervals))
    slot = SimpleNamespace(b=bass,pcs=tones,must=tones[1:],degrees={3:tones[1]})
    return string_player.choose('viol',slot,previous,1.,tones,None,rich,bass)


def next_note(bass, span, grip):
    return dict(grip=choose(bass,previous=grip,rich=False),start=1.,span=span,
                connected=True,strong=False)


def attempt(grip, following):
    current = play(grip,0.,1.,connected=True,strong=True)
    try:
        return current,play(state=current[2],**following(grip))
    except ValueError as exc:
        if str(exc) != DEADLINE:
            raise
        return None


class SecondGuard(unittest.TestCase):
    def test_known_failures(self):
        # An open upper D and an open lower A both leave only 9 ms
        # idle. Their stopped alternatives leave time for the crossing.
        for m, keys, target, duration, replacement in (
                (59,[59,62],43,.0625,((3,7),(2,5))),
                (57,[57,64],42,1/12,((3,5),(2,7)))):
            grip = choose(m,(3,7))
            following = lambda pair: next_note(target,duration,pair)
            self.assertEqual(pitches('viol',grip),keys)
            self.assertIsNone(attempt(grip,following))
            result = reroute(grip,None,0.,1.,True,True,None,following)
            self.assertEqual(result,replacement)
            self.assertEqual(pitches('viol',result),keys)
            self.assertEqual(following(grip),following(result))
            current, future = attempt(result,following)
            self.assertEqual([n[0] for n in current[0]],keys)
            self.assertEqual([n[0] for n in future[0]],[target])
            self.assertGreater(future[0][0][2]-future[0][0][1],.010)
            self.assertGreaterEqual(future[1]['delay_s']+current[2]['idle']+1e-9,
                                    future[1]['crossing_s'])

    def test_scope(self):
        grip = choose(59,(3,7))
        def unreachable(_):
            self.fail('A single course or failed first play cannot trigger another search')
        single = ((1,0),)
        self.assertEqual(reroute(single,None,0.,1.,True,True,None,unreachable),single)
        self.assertEqual(reroute(grip,None,0.,.011,True,True,None,unreachable),grip)
        # A different grip for the same future pitch is a different hand.
        def moved(pair):
            args = next_note(43,.0625,pair)
            if pair != grip:
                args['grip'] = ((6,5),)
            return args
        self.assertEqual(reroute(grip,None,0.,1.,True,True,None,moved),grip)
        failed = lambda pair: next_note(43,.012,pair)
        self.assertTrue(all(attempt(p,failed) is None for p in shapes('viol',59,(62,))))
        self.assertEqual(reroute(grip,None,0.,1.,True,True,None,failed),grip)
        def invalid(pair):
            self.assertEqual(pair,grip)
            return next_note(43,0.,pair)
        self.assertEqual(reroute(grip,None,0.,1.,True,True,None,invalid),grip)

    def test_lift_rollback_and_incoming_hand(self):
        grip = choose(59,(3,7))
        following = lambda pair: next_note(43,.0625,pair)
        state = play(((3,0),),0.,.7,connected=True)[2]
        snapshot = deepcopy(state)
        def detached(pair,lift):
            return play(pair,0.,1.,state,connected=False,strong=True,lift=lift)
        blocked = (.96,.99)
        raw = detached(grip,blocked)
        self.assertFalse(raw[1]['division'])
        with self.assertRaisesRegex(ValueError,DEADLINE):
            play(state=raw[2],**following(grip))
        # Replaying the declined lift without it already saves this hand.
        play(state=detached(grip,None)[2],**following(grip))
        self.assertEqual(reroute(grip,state,0.,1.,False,True,blocked,following),grip)
        accepted = (.35,.65)
        self.assertTrue(detached(grip,accepted)[1]['division'])
        other = reroute(grip,state,0.,1.,False,True,accepted,following)
        self.assertNotEqual(other,grip)
        current = detached(other,accepted)
        self.assertTrue(current[1]['division'])
        play(state=current[2],**following(other))
        self.assertEqual(state,snapshot)

    def test_single_course_exit_changes_reach(self):
        window = (.50,.75)
        def early_only(key,on,off):
            return min(off,.5)-on >= .030
        for m,duration,expected in ((52,.0625,((3,0),(2,2))), (57,.05,((3,5),(2,7)))):
            grip = choose(m,(3,7))
            following = lambda pair: next_note(38,duration,pair)
            old = reroute(grip,None,0.,1.,True,True,window,following)
            result = reroute(grip,None,0.,1.,True,True,window,following,allow_return=early_only)
            self.assertNotEqual(old,result)
            self.assertEqual(result,expected)
            self.assertEqual(pitches('viol',grip),pitches('viol',result))
            self.assertEqual(following(grip),following(result))
            _,info,after = play(result,0.,1.,connected=True,strong=True,lift=window,
                                allow_return=early_only)
            self.assertEqual(info['upperExit'],window[0])
            self.assertTrue(after['singleExit'])
            play(state=after,**following(result))

    def test_control_panel(self):
        # Count role and register choices, not independent musical examples.
        # Compare each decision with exhaustive same-pitch pairs under play.
        pairs = [choose(m,intervals) for m,intervals in
                 product(range(38,65),((3,7),(4,7),(3,8),(4,9)))]
        pairs = [g for g in pairs if len(g)==2]
        self.assertEqual(len(pairs),96)
        for duration,rescued,refused in ((.125,0,0),(.100,0,0),(1/12,24,24),(.0625,42,262)):
            counts = Counter()
            for grip,bass in product(pairs,range(38,65)):
                following = lambda pair: next_note(bass,duration,pair)
                before = attempt(grip,following)
                result = reroute(grip,None,0.,1.,True,True,None,following)
                self.assertTrue(reachable('viol',result))
                self.assertEqual(pitches('viol',grip),pitches('viol',result))
                self.assertEqual(following(grip),following(result))
                if before:
                    self.assertEqual(result,grip)
                    counts['unchanged'] += 1
                    continue
                low,high = pitches('viol',grip)
                legal = [c for c in shapes('viol',low,(high,)) if
                         following(c)==following(grip) and attempt(c,following)]
                if legal:
                    self.assertIn(result,legal)
                    counts['rescued'] += 1
                else:
                    self.assertEqual(result,grip)
                    counts['stillRefused'] += 1
            self.assertEqual(counts.total(),2592)
            self.assertEqual((counts['rescued'],counts['stillRefused']),(rescued,refused))
            print(f'{duration*1000:.3f} ms',dict(counts),flush=True)


if __name__=='__main__':
    unittest.main()
