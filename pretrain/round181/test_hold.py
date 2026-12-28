"""Synthetic checks with the same physical hand and history guards as the player."""
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
folder = HERE.parents[1] / 'local/round180'
if not folder.exists():
    folder = HERE.parent / 'fit180/seal180'
parent = folder / json.loads((folder / 'candidate.json').read_bytes())['source']
sys.path[:0] = [str(HERE), str(parent)]
import overhold181 as h


def passage(pitches=(60, 64, 67), ends=(120, 245, 410), times=(0, 100, 200)):
    actions, fingers = [], []
    for j, (m, t, u) in enumerate(zip(pitches, times, ends, strict=True)):
        actions.append(dict(m=m, on=t/960, end=u/960, hand='R', kind='strand', i=0, event=0))
        fingers.append(dict(tick=t, pitch=m, end=u, hand='R', finger=1+2*j))
    slot = dict(d=2, t=0, event=0, part=0, role='53', pcs=[0,4,7])
    return dict(actions=actions, structure=[slot], trajectory=[dict(mpb=960000)],
                voicelines=[{}], fingering=dict(assignments=fingers),
                instrument='harpsichord', round024=dict(omit=[], sha256='test'))


class Overlap(unittest.TestCase):
    def test_chord(self):
        p = passage()
        [(index, old, new, kind)] = list(h.offers(p))
        self.assertEqual((index,kind), (0,'chord'))
        self.assertEqual(new[1], 245)
        self.assertEqual(old[:1]+old[2:], new[:1]+new[2:])
        self.assertEqual(list(h.offers(p,uniform=True)), [])

    def test_passing_note(self):
        first = next(h.offers(passage((60,62,67), ends=(94,245,410))))
        self.assertEqual(first[2][1], 119)
        self.assertEqual(first[3], 'line')

    def test_avoid_ornament_and_gap(self):
        self.assertFalse(list(h.offers(passage((60,62,60)))))
        self.assertFalse(list(h.offers(passage(ends=(25,245,410)))))

    def test_no_reach_through_reuse(self):
        f = dict(pitch=60, finger=1)
        for pitch, finger, expected in [(60,1,144), (62,1,162), (58,2,168)]:
            upcoming = dict(tick=200, pitch=pitch, hand='R', finger=finger)
            self.assertEqual(h.reach(f,[upcoming],260,int),expected)

    def test_harmony_and_history(self):
        for override in [dict(role='76'),dict(part=1),dict(d=.25),dict(d=1)]:
            p = passage()
            p['structure'][0].update(override)
            self.assertFalse(list(h.offers(p)))
        for override in [dict(omit=[0]),dict(join29=dict(keep=1))]:
            p = passage()
            p['round024'].update(override)
            self.assertFalse(list(h.offers(p)))

    def test_restores_only_unique_nearby_attacks(self):
        key = ('place','R',60)
        events = [(205,320,60,'R','place',True)]
        self.assertEqual(h.restore(events,{key:200},18)[0][0],200)
        self.assertEqual(h.restore(events,{key:175},18),events)
        self.assertEqual(h.restore(events,{('spread','R',60):200},18),events)
        p = passage((60,62,60))
        for n in p['actions']:
            n.update(i=1,kind='place')
        self.assertNotIn(key,h.anchors(p,0)[1])

    def test_commit_is_exact_or_abstains(self):
        planner = SimpleNamespace(kb=SimpleNamespace(ticks=lambda s:round(1000*s)),log=[{}])
        events = [(0,120,60,'R','strand',True),(0,180,40,'L','bass',True)]
        plan = {0:{(0,120,60,'strand'):245}}
        token = h.pending.set((plan,{}))
        try:
            result = h.apply(planner,0,events)
            self.assertEqual(result,[(0,245,60,'R','strand',True),events[1]])
            plan[0][(1,120,60,'strand')] = 250
            self.assertEqual(h.apply(planner,0,events),events)
        finally:
            h.pending.reset(token)
        self.assertIs(h.apply(planner,0,events),events)

    def test_respect_existing_ratings_and_organ(self):
        with patch.object(h,'preserved',return_value={'test'}):
            for instrument in ('harpsichord','organ'):
                p = passage()
                p['instrument'] = instrument
                if instrument=='organ':
                    p['round024']['sha256']='other'
                self.assertIs(h.rehearse(None,(),{},p,None,None),p)


if __name__ == '__main__':
    unittest.main()
