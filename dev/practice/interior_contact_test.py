"""Independent checks on an upper-course lift while the bass remains bowed.

Run .venv/bin/python -IB dev/practice/interior_contact_test.py.
validate_interior compares (notes, info, hand) before and after a proposal,
before either is committed. Keep a copy of the first if proposing in place.
"""
from copy import deepcopy
import json
from math import isclose
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'pretrain/instrument_practice'))
from hands import TUNINGS, fingering, hand_release, reachable
from viol_gesture import play, rest


# Existing instrument assumptions from VIOL.md. Tilting from two courses
# to the bass alone and back costs two half-course traversals.
HAIR = .600
TURN = .025
TILT = .016 / 2
EPS = 1e-8
PAIR = ((6, 0), (5, 2))


def near(x, y):
    assert isclose(x, y, abs_tol=EPS, rel_tol=0), (x, y)


def validate_interior(plain, candidate, *, incoming=None, min_contact=.055, min_rest=.055):
    """Return the added (leave, back) pairs, or () for an unchanged gesture.

    The new upper contacts can split existing upper notes. They cannot eat
    into earlier gaps, change the common stroke or edit a previous rejoin.
    The gap measures unbowed time. An open string may still ring throughout.
    """
    if not __debug__:
        raise RuntimeError('Run the contact audit with assertions enabled')
    old, plan, state = plain
    notes, info, hand = candidate
    assert hand == state and json.loads(json.dumps(hand, allow_nan=False)) == hand
    for field in ('bow','slur','strokes','contacts','crossing_s','delay_s','neck_m'):
        assert info[field] == plan[field], field
    shape = tuple(map(tuple, hand['shape']))
    assert len(shape) == 2 and reachable('viol', shape) and not info['slur']
    low, high = shape
    assert low[0] == high[0]+1
    fingers = fingering(shape)
    assert [(c['course'], c['fret'], c['finger']) for c in info['contacts']] == [
        (course, fret, finger) for (course, fret), finger in zip(shape, fingers, strict=True)]
    keys = {c: TUNINGS['viol'][c-1]+f for c, f in shape}
    assert keys[low[0]] < keys[high[0]]
    strokes = info['strokes']
    assert strokes[0]['direction'] == info['bow']
    if incoming is not None:
        previous = tuple(map(tuple, incoming['shape']))
        plane = lambda grip: sum(c for c, _ in grip)/len(grip)
        crossing = .016*abs(plane(previous)-plane(shape))
        near(info['crossing_s'], crossing)
        assert incoming['idle']+info['delay_s']+EPS >= max(
            crossing, TURN, hand_release('viol',previous,shape))
        pos = strokes[0]['position'][0]
        assert abs(pos-incoming['pos']) <= .90*max(0, incoming['idle']-.060)+EPS

    def per_stroke(events):
        by = [{low[0]:[], high[0]:[]} for _ in strokes]
        assert list(events) == sorted(events, key=lambda n:(n[1], n[0]))
        for note in events:
            m, on, off, tag = note
            assert type(tag) is int and 0 <= tag < 512 and on < off
            course = (tag >> 1) & 7
            assert course in keys and keys[course] == m
            assert bool(tag & 128) == (dict(shape)[course] == 0)
            matches = [k for k, s in enumerate(strokes)
                       if s['on']-EPS <= on < off <= s['off']+EPS]
            assert len(matches) == 1, 'A contact crosses a bow turn'
            k = matches[0]
            assert (tag & 1) == int(strokes[k]['direction'] < 0)
            assert (tag >> 4) & 3 == strokes[k]['dynamic']
            line = by[k][course]
            assert bool(tag & 64) == bool(line)
            line.append(note)
        return by

    added = []
    for i, (s, before, after) in enumerate(zip(strokes, per_stroke(old), per_stroke(notes), strict=True)):
        a, b = s['position']
        assert min(a,b) >= 0 and max(a,b) <= HAIR and s['direction'] in (-1,1)
        assert .11 <= s['speed_m_s'] <= .34
        near(b-a, (s['off']-s['on'])*s['direction']*s['speed_m_s'])
        if i:
            prev = strokes[i-1]
            near(s['on']-prev['off'], TURN)
            near(a, prev['position'][1])
            assert s['direction'] == -prev['direction']
        bass = after[low[0]]
        assert len(bass) == 1 and bass == before[low[0]], 'Changed bass'
        near(bass[0][1], s['on'])
        upper = after[high[0]]
        assert upper and upper[0][1] == s['on']
        if i+1 < len(strokes):
            near(bass[0][2], s['off'])
            near(upper[-1][2], s['off'])
        near(max(bass[0][2],upper[-1][2]), s['off'])
        # Each original upper contact must be recovered exactly by gluing
        # adjacent fragments. Check both occupied courses at the rejoin.
        used = 0
        for pitch, on, off, tag in before[high[0]]:
            pieces = [n for n in upper if on <= n[1] < n[2] <= off]
            assert pieces and pieces[0][1] == on and pieces[-1][2] == off
            assert pieces[0][3] == tag
            used += len(pieces)
            if len(pieces) == 1:
                continue
            for n in pieces:
                assert min(n[2],bass[0][2])-n[1]+EPS >= max(.055,min_contact)
            for left, right in zip(pieces,pieces[1:]):
                assert right[0] == pitch and right[3] == (tag | 64)
                assert right[1]-left[2]+EPS >= max(.055,min_rest,2*TILT)
                added.append((left[2],right[1]))
        assert used == len(upper)
    near(strokes[-1]['position'][1],hand['pos'])
    near(strokes[-1]['speed_m_s'],hand['speed'])
    assert strokes[-1]['direction'] == hand['direction']
    near(strokes[-1]['off']+hand['idle'], strokes[0]['on']-info['delay_s']+hand['span'])
    return tuple(added)


class UpperCourse(unittest.TestCase):
    def test_middle_stroke_only(self):
        for shape in (PAIR, ((6,2),(5,0)), ((4,1),(3,2))):
            plain = play(shape, 5., 16., connected=True)
            s = plain[1]['strokes'][1]
            self.assertLess(s['direction'],0)
            window = s['on']+.41, s['on']+.81
            result = play(shape, 5., 16., connected=True, lift=window)
            self.assertTrue(result[1]['division'])
            self.assertEqual(validate_interior(plain,result), (window,))
            self.assertEqual(len(result[0]),len(plain[0])+1)

    def test_refuse_at_edges_and_reversal(self):
        plain = play(PAIR, 0., 8., connected=True)
        turn = plain[1]['strokes'][0]['off']
        last = plain[0][-1][2]
        for window in ((.054,.4),(.7,.754),(last-.4,last-.054),
                       (turn-.2,turn+.2),(turn-.1,turn+.01),(1.,.9)):
            with self.subTest(window=window):
                result = play(PAIR, 0., 8., connected=True, lift=window)
                self.assertFalse(result[1]['division'])
                self.assertEqual(result,plain)
                self.assertEqual(validate_interior(plain,result), ())

    def test_detached_replanning_must_not_leak(self):
        plain = play(PAIR,0.,4.04,strong=True)
        for window in ((.70,1.10),(2.02,3.03)):
            proposal = play(PAIR,0.,4.04,strong=True,lift=window)
            # The raw scheduler currently shortens damping even on refusal.
            # An independent interior pass must reject any such change.
            if proposal[2] != plain[2]:
                with self.assertRaises(AssertionError):
                    validate_interior(plain,proposal)
            else:
                self.assertEqual(validate_interior(plain,proposal),
                                 (window,) if proposal[1]['division'] else ())

    def test_open_tail_is_not_double_contact(self):
        shape = ((6,2),(5,0))
        plain = play(shape,0.,2.,connected=True)
        candidate = play(shape,0.,2.,connected=True,lift=(1.60,1.935))
        # The open upper has 56 ms left but the stopped bass only 43.8 ms.
        if candidate[1]['division']:
            with self.assertRaises(AssertionError):
                validate_interior(plain,candidate)
        else:
            self.assertEqual(candidate,plain)

    def test_preserve_existing_rejoin(self):
        plain = play(PAIR,0.,3.,connected=True,lift=(2.,2.5))
        for note in plain[0]:
            note[3] |= 256
        candidate = deepcopy(plain)
        m, on, off, tag = candidate[0][1]
        candidate[0][1:2] = [[m,on,.7,tag],[m,1.,off,tag|64]]
        self.assertEqual(validate_interior(plain,candidate), ((.7,1.),))
        with self.assertRaises(AssertionError):
            validate_interior(plain,candidate,min_rest=.35)
        for index, field, delta in ((0,2,-.1),(2,2,.1),(3,1,-.1)):
            altered = deepcopy(candidate)
            altered[0][index][field] += delta
            with self.assertRaises(AssertionError):
                validate_interior(plain,altered)

    def test_incoming_crossing_and_continuation(self):
        prior = play(((1,4),),0.,.6,connected=True)[2]
        initial = deepcopy(prior)
        plain = play(PAIR,4.,3.,prior,connected=True)
        self.assertGreater(plain[1]['delay_s'],0)
        early = play(PAIR,4.,3.,prior,connected=True,lift=(4.080,4.6))
        self.assertEqual(early,plain)
        window = (4.85,5.14)
        result = play(PAIR,4.,3.,prior,connected=True,lift=window)
        self.assertEqual(validate_interior(plain,result,incoming=prior),(window,))
        self.assertEqual(prior,initial)
        for pause in (0.,.012,.5):
            original = rest(plain[2],pause)
            resumed = rest(json.loads(json.dumps(result[2],allow_nan=False)),pause)
            self.assertEqual(play(((2,4),),0.,.5,resumed), play(((2,4),),0.,.5,original))
        local = play(PAIR,0.,3.,prior,connected=True,lift=(.85,1.14))
        self.assertEqual(local[2],result[2])

    def test_corrupt_contact(self):
        plain = play(PAIR,0.,3.,connected=True)
        result = play(PAIR,0.,3.,connected=True,lift=(.75,.95))
        self.assertEqual(validate_interior(plain,result), ((.75,.95),))
        for flag in (1,2,16,64,128,256):
            bad = deepcopy(result)
            bad[0][-1][3] ^= flag
            with self.assertRaises(AssertionError):
                validate_interior(plain,bad)
        for bad_grip in (((6,0),(4,1)),((6,1),(5,7)),((6,0),(6,1))):
            with self.assertRaises(ValueError):
                play(bad_grip,0.,3.,lift=(.75,.95))


if __name__=='__main__':
    unittest.main()
