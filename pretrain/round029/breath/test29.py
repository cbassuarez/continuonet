"""Source integrity, cut causality, held-work fits and separate player checks."""
from pathlib import Path
import sys,json,unittest
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import learn29 as learn
import extract29
import entry29
import numpy as np


class Study(unittest.TestCase):
    def test_timing(self):
        for t,b in [(0,0),(19999,0),(20000,1),(40000,2),(59999,2),(60000,3),(120000,3),(None,4)]:
            self.assertEqual(entry29.category(t),b)
        for t in (-1,120001):
            with self.assertRaises(ValueError):
                entry29.category(t)
        self.assertIsNone(entry29.first([(60,120001,200000),(49,0,35000)],49,0))

    def test_future(self):
        seen=0
        compared=0
        # Deleting the complete future, including every release beyond the cut, may not
        # change support, prior-grip inputs or a predicted probability.
        for _,plan,anchors,contacts,notes,manual in extract29.read():
            stages=entry29.phase(plan)
            for i in range(1,len(plan)):
                if anchors[i] is None or anchors[i-1] is None:
                    continue
                cut=anchors[i][0]
                past=[(m,a,min(b,cut+1)) for m,a,b in contacts if a<cut]
                bass=[None if r is None else (r[0],min(cut+1,r[1])) for r in anchors[:i]]
                bass.append((cut,cut+1))
                x=entry29.before(plan,stages,i,anchors,contacts)
                self.assertEqual(x,entry29.before(plan,stages,i,bass,past))
                compared+=1
                if x[0] is not None:
                    seen+=1
                    if seen%31==0:
                        a=entry29.estimate(plan,i,anchors,contacts)
                        self.assertEqual(a,entry29.estimate(plan,i,bass,past))
                        self.assertFalse(a['enabled'])
                        self.assertAlmostEqual(sum(a['probability'].values()),1.)
        self.assertEqual(seen,2211)
        self.assertGreater(compared,15000)

    def test_fit(self):
        d=learn.load()
        train=learn.subset(d,d['work']<=3)
        for name,net in entry29.load()['models'].items():
            ref=learn.fit(train,learn.ARM[name])
            self.assertTrue(np.allclose(ref['weights'],net['weights'],rtol=1e-10,atol=1e-10))
        with self.assertRaises(AssertionError):
            learn.fit(d,[])
        m=learn.mass(train)
        for musician in set(train['player']):
            self.assertAlmostEqual(m[train['player']==musician].sum(),1/7)
        result=json.loads((HERE/'results.json').read_bytes())
        self.assertEqual(result['passed'],[])
        self.assertFalse(entry29.load()['enabled'])
        for w in ('4','5'):
            for arm in learn.EXTRA:
                self.assertFalse(result['gates'][arm][w]['brier'])

    def test_instruments(self):
        result=json.loads((HERE/'piano.json').read_bytes())
        self.assertEqual(result['performance_issues'],{})
        for tag,rows in result['rows'].items():
            self.assertEqual(len(rows),10)
            self.assertEqual(sum(r['returning']['brief'] for r in rows),0)
            self.assertEqual(sum(r['score']['period_ratio']>=1 for r in rows),8)
        actual=json.loads((HERE/'emitted.json').read_bytes())
        self.assertEqual(actual['declines'],[])
        v=actual['observed']['total']
        self.assertEqual(v['total'],232)
        self.assertEqual(v['same_gap'],v['supported'])
        self.assertEqual(len(actual['controlled']),5)
        for r in actual['controlled']:
            x,y=r['before'],r['after']
            for k in ('lead','history','all_gap','instrument'):
                self.assertEqual(x[k],y[k])
            self.assertEqual(y['instrument'],'organ')
            self.assertGreater(y['wait'],x['wait'])
            self.assertLess(x['gap'],45)
            self.assertTrue(55<=y['gap']<57)


if __name__=='__main__':
    unittest.main()
