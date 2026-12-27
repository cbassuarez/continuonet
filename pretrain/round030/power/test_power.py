"""Independent checks of the probability marginal and frozen controls."""
from math import log, exp
from pathlib import Path
import json,sys,unittest
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from marginal import coupled,switch_probability,tilted,chance,needed
from overlap import across


class Probability(unittest.TestCase):
    def test_exact(self):
        self.assertEqual(switch_probability([0],[9]),0)
        self.assertEqual(switch_probability([4,-3,1],[1,-6,-2]),0)
        self.assertEqual(switch_probability([20000,-20000],[-20000,20000]),1)
        self.assertAlmostEqual(switch_probability([0,-2],[0,3]),1/(1+exp(-3))-1/(1+exp(2)))
        self.assertAlmostEqual(switch_probability([0,0],[0,1e-13])*1e13,.25)
        for x,y in (([0],[1,2]),([],[]),([0],[np.nan]),([0,np.inf],[0,1])):
            with self.assertRaises(ValueError):
                coupled(x,y)

    def test_classes(self):
        rng=np.random.default_rng(301)
        for k in (2,3,6,30):
            for _ in range(10):
                x,y=rng.normal(size=(2,k))*4
                g=coupled(x,y)
                self.assertAlmostEqual(g['switch'],1-sum(g['stay']))
                self.assertAlmostEqual(g['switch'],sum(g['enter']))
                self.assertAlmostEqual(g['switch'],switch_probability(y,x))
                for i in range(k):
                    self.assertAlmostEqual(g['before'][i],g['stay'][i]+g['leave'][i])
                    self.assertAlmostEqual(g['after'][i],g['stay'][i]+g['enter'][i])

    def test_sample(self):
        g=np.random.default_rng(302).gumbel(size=(200000,3))
        a,b=tilted([0,-.9,.6],-.7),tilted([0,-.9,.6],1.2)
        x,y=map(lambda q:np.argmax(g+q,axis=1),(a,b))
        r=coupled(a,b)
        self.assertGreater(r['switch'],max(abs(u-v) for u,v in zip(r['before'],r['after'])))
        self.assertLess(abs(np.mean(x!=y)-r['switch']),.004)
        for k in range(3):
            self.assertLess(abs(np.mean((x==k)&(y==k))-r['stay'][k]),.004)

    def test_exposure(self):
        self.assertEqual(chance([]),0)
        self.assertEqual(chance([0,1]),1)
        self.assertIsNone(needed(0,.95))
        self.assertEqual(needed(1,.95),1)
        for p in (.01,.005,.4):
            n=needed(p,.95)
            self.assertGreaterEqual(chance([p]*n),.95)
            self.assertLess(chance([p]*(n-1)),.95)

    def test_overlap(self):
        base=dict(seed=1,case='a',slot=16,logits=(0.,.3,-.1))
        first=dict(base,lag=8,old=0,correction=(0.,.25))
        second=dict(base,lag=16,old=1,correction=(-.4,0.))
        g=across([first,second,dict(first,case='b')])
        self.assertEqual(g['draws'],1)
        self.assertAlmostEqual(g['chance'],switch_probability(
            tilted(base['logits'],-.4),tilted(base['logits'],.25)))

    def test_panels(self):
        report=json.loads((HERE/'gates.json').read_bytes())
        self.assertEqual(sum(r['strict_pairs'] for r in report['by_lag'].values()),32)
        for r in report['by_lag'].values():
            self.assertEqual(r['strict']['changed_seeded'],0)
            self.assertEqual(r['same_flag_switch'],0)
            self.assertEqual(r['muted_pair_switch'],0)
        data=json.loads((HERE/'acord.json').read_bytes())['groups']
        for d in ('8','16'):
            self.assertEqual(sum(group[d]['counts']['supervised'] for group in data.values()),8586)
            for group in data.values():
                row=group[d]
                self.assertEqual(row['counts'].get('contiguous',0),row['all']['n'])
                self.assertLessEqual(row['same']['n'],row['all']['n'])
        self.assertEqual(data['5']['16']['all']['n'],0)
        overlap=json.loads((HERE/'overlap.json').read_bytes())
        self.assertEqual(overlap['strict']['draws'],16)
        self.assertLess(overlap['strict']['chance'],.2)


if __name__=='__main__':
    unittest.main()
