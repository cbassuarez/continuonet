"""Offline invariants, run with python -B pretrain/round024/closing/test_closing24.py."""
from hashlib import sha256
import json
from math import exp
from pathlib import Path
import unittest

if __package__:
    from . import closing24 as clock
else:
    import closing24 as clock

HERE=Path(__file__).resolve().parent


def load(name):
    return json.loads((HERE/name).read_text())


def example(count=12,cycles=1):
    return dict(time_signature=[3,4],meter=3,
        bass=[(0,i*1.5,1.5) for i in range(count)],
        structure=[dict(event=i,beat=(i%2)*1.5,cycle=i*cycles//count) for i in range(count)])


class Clock(unittest.TestCase):
    def test_explicit_pulse(self):
        self.assertEqual(clock.pulse(3,4,1.5),(1.,False,False))
        self.assertEqual(clock.pulse(6,8,1.5),(1.5,False,True))
        self.assertEqual(clock.pulse(2,2,1.),(2.,False,False))
        self.assertEqual(clock.pulse(4,4,1.),(1.,False,True))
        self.assertEqual(clock.pulse(12,8,3.),(1.5,False,True))
        score=example()
        plan=clock.score(score)
        other=clock.score(dict(score,time_signature=[6,8]))
        self.assertNotEqual(clock.predict(plan,9,[.56]*9)['base'],clock.predict(other,9,[.56]*9)['base'])
        self.assertEqual(clock.score(dict(score,time_signature=None))[0]['source'],'quarter_count')
        for cfg in (dict(meter=4),dict(meter='6/8'),dict(time_signature=(3,0)),dict(time_signature=(3,3))):
            with self.assertRaises(ValueError):
                clock.score(dict(score,**cfg))

    def test_expanded_scope(self):
        repeat=clock.score(example(cycles=2))
        first=clock.score(example(count=6))
        self.assertEqual(clock.describe(first,4),'approach')
        self.assertEqual(clock.describe(first,3),'preparation')
        self.assertEqual(clock.describe(repeat,3),'body')
        for j in (4,5):
            q=clock.predict(repeat,j,[.6]*j)
            self.assertEqual(q['phase'],'repeat')
            self.assertIsNone(q['forecast'])
        for j,name in enumerate(('preparation','approach','arrival'),9):
            q=clock.predict(repeat,j,[.6]*j)
            self.assertEqual(q['phase'],name)
            self.assertEqual(q['preparation_factor'],1.)
            if name=='arrival':
                self.assertIsNone(q['base'])
            else:
                self.assertAlmostEqual(q['forecast']/q['base'],exp(clock.model()['offset'][name]))
                self.assertLess(q['band'][0],q['forecast'])
                self.assertGreater(q['band'][1],q['forecast'])

    def test_observed_prefix(self):
        score=example()
        plan=clock.score(score)
        q=clock.predict(plan,10,[.6]*10)
        self.assertEqual(q['prefix'],8)
        self.assertEqual(q,clock.predict(plan,10,[1.1,.28]+[.6]*8))
        self.assertNotEqual(q,clock.predict(plan,10,[.6]*9+[.8]))
        self.assertEqual(q,clock.predict(clock.score(dict(score,actions=[None],tempo=[-1])),10,[.6]*10))
        self.assertAlmostEqual(2*q['forecast'],clock.predict(plan,10,[1.2]*10)['forecast'])
        for bad in ([.6]*9,[.6]*11,[.6]*9+[float('nan')],[.6]*9+[0.]):
            with self.assertRaises(ValueError):
                clock.predict(plan,10,bad)
        with self.assertRaises(ValueError):
            clock.predict(plan,12,[.6]*12)
        self.assertIsNone(clock.predict(plan,10,[.6]*7+[None,.6,.6])['base'])
        self.assertIsNone(clock.predict(clock.score(example(4)),2,[.6]*2)['base'])

    def test_written_gap(self):
        plan=clock.score(example())
        for r in plan[8:]:
            r['start']+=1.
        self.assertEqual(clock.describe(plan,6),'rest')
        self.assertEqual(clock.describe(plan,7),'rest')
        self.assertEqual(clock.predict(plan,8,[.7]*8)['prefix'],0)
        self.assertIsNone(clock.predict(plan,10,[.7]*10)['forecast'])

    def test_frozen_results(self):
        core=load('checks.json')
        extension=load('supplement.json')
        replay=load('replay.json')
        separate=load('returns.json')
        for record,name in ((core,'PLAN.md'),(extension,'SUPPLEMENT.md'),
                            (replay,'SUPPLEMENT.md'),(separate,'RETURNS.md')):
            self.assertEqual(record['plan'],sha256((HERE/name).read_bytes()).hexdigest())
        self.assertEqual(core['clock_sha256'],sha256((HERE/'clock.json').read_bytes()).hexdigest())
        self.assertFalse(clock.model()['enabled'])
        self.assertFalse(all(core['gate'].values()))
        for w in ('4','5'):
            point=extension['acord']['terminal'][w]['meter']
            self.assertLess(point['installed'],point['learned'])
            self.assertLess(point['learned'],point['raw'])
            self.assertEqual(core['held'][w]['approach']['mae']['ending'],point['learned'])
        self.assertEqual(sum(load('parity.json')['agreement'].values()),
                         sum(w['observations'] for w in core['sizes'].values()))
        self.assertEqual(len(replay['cases']),9)
        for name,r in replay['cases'].items():
            self.assertNotIn('failed',r)
            self.assertTrue(r.get('same_as_R023',True))
            self.assertEqual(r['phases'].get('repeat',0),2*(r['cycles']-1))
            if name in ('major','minor','short312'):
                self.assertEqual(r['compared'],0)


if __name__=='__main__':
    unittest.main()
