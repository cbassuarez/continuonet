"""Boundary, data separation, probability and frozen-player regression checks."""
from fractions import Fraction as Q
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import collect27
import learn27
import play27
import space27


class Cases(unittest.TestCase):
    def test_cut(self):
        t = Q(1,3)
        heads = [(0,t,49,False),(0,1,60,False),(t,1,71,False),
                 (t+Q(1,4),2,63,False),(t+Q(1,2),2,49,False),(t,2,74,True)]
        self.assertEqual(collect27.upper(t,1,48,heads),dict(start=1,held=2,inside=1,gap=12))
        self.assertEqual(collect27.upper(t,Q(1,4),48,heads),dict(start=1,held=2,inside=0,gap=12))
        self.assertEqual(collect27.upper(t,1,48,[]),dict(start=0,held=0,inside=0,gap=None))

    def test_exposed(self):
        x = dict(prev=43,nxt=52,bass=48,duration=1,beat=0,prev_d=1,next_d=1)
        self.assertTrue(space27.support(x))
        for patch in [dict(prev=48),dict(nxt=49),dict(prev=47),dict(duration=2),dict(bass=46)]:
            self.assertFalse(space27.support(dict(x,**patch)))
        self.assertTrue(space27.support(dict(x,prev=None)))
        u = dict(held=0,inside=0,start=1,gap=9)
        self.assertGreater(space27.quiet(u),space27.quiet(dict(u,inside=1)))
        self.assertGreater(space27.quiet(dict(u,gap=17)),space27.quiet(u))
        self.assertEqual(space27.rank(x,u),space27.rank(dict(x,source='no'),u))

    def test_matched(self):
        rows = [dict(file='a',label='mordent',x=dict(duration=1)),
                dict(file='a',label='plain',x=dict(duration=1)),
                dict(file='a',label='trill',x=dict(duration=1)),
                dict(file='a',label='plain',x=dict(duration=2)),
                dict(file='b',label='plain',x=dict(duration=1))]
        self.assertEqual(list(learn27.contrasts(rows,mordent=True)),[(0,[1])])
        self.assertEqual(list(learn27.contrasts(rows)),[(0,[1]),(2,[1])])
        np = learn27.np
        m = learn27.metrics(np.array([0,1,-1]))
        self.assertTrue(np.allclose(m[:,0],[.5,1,0]))
        self.assertAlmostEqual(m[0,1],.6931471805599453)
        self.assertTrue(np.allclose(m[0,2:],[.25,.5,1]))

    def test_local_fit(self):
        rows = learn27.load()
        training = [r for r in rows if r['fold']=='train']
        held = [r for r in rows if r['fold']=='test']
        self.assertFalse({r['group'] for r in training}&{r['group'] for r in held})
        self.assertEqual(len(rows),103003)
        self.assertEqual(len(list(learn27.contrasts(training,strict=True,mordent=True))),6)
        self.assertEqual(len(list(learn27.contrasts(held,strict=True,mordent=True))),46)
        self.assertTrue(learn27.np.allclose(learn27.train(training),space27.load(),rtol=0,atol=1e-9))
        with self.assertRaises(AssertionError):
            learn27.train(training+[held[0]])
        report = json.loads((HERE/'results.json').read_bytes())
        self.assertFalse(report['gate']['passed'])
        self.assertEqual(report['mordent_strict']['held_mean']['chance']['accuracy'],.5)
        check = json.loads((HERE/'sensitivity.json').read_bytes())
        self.assertEqual(check['strict']['by_source']['joint'],report['mordent_strict']['held_mean']['joint'])
        self.assertEqual(check['both_neighbors']['compared_marks'],19)

    def test_local_player(self):
        rows = json.loads((learn27.OUT/'panel.json').read_bytes())
        summary = json.loads((HERE/'playing.json').read_bytes())['summary']
        self.assertEqual(play27.summarize(rows),summary)
        t = summary['total']
        self.assertEqual(t['slots'],sum(t['vetoes'].values())+t['verified'])
        self.assertEqual((t['requests'],t['no_source'],t['verified'],t['choices']),(63,0,49,13))
        for r in rows:
            if r['name'] in play27.NEGATIVE:
                self.assertFalse(r['played'])
            self.assertEqual(r['eligible'],len(r['played']))
            for p in r['played']:
                self.assertNotEqual(p['output'],p['digest'])
                self.assertEqual(p['fingers'][0],p['fingers'][2])
                self.assertNotEqual(p['fingers'][0],p['fingers'][1])
                self.assertGreaterEqual(p['sustain_ms'],310)
                self.assertGreaterEqual(p['share'],.55)
                self.assertGreaterEqual(p['lowest_interval'],9)


if __name__ == '__main__':
    unittest.main()
