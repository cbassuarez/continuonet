"""Portable detector and end-to-end statistical invariants."""
from hashlib import sha256
from pathlib import Path
import json
import sys
import unittest

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import pairs25 as law


def read(file):
    return json.loads((HERE/file).read_text())


class Pairs(unittest.TestCase):
    def test_observation(self):
        low=(60,0.,.41)
        high=(67,.080,.24)
        old=(64,-.15,.21)
        self.assertEqual(law.observe(40,.6,[high,old,low])['kind'],'up')
        self.assertEqual(law.observe(40,.6,[high,old,low])['status'],'inner')
        self.assertEqual(law.observe(40,.6,[high,low])['status'],'free')
        self.assertEqual(law.observe(40,.6,[low,(67,.047,.2)])['kind'],'compact')
        self.assertEqual(law.observe(40,.6,[low,(67,.048,.2)])['kind'],'up')
        self.assertEqual(law.observe(40,.6,[(67,0.,.4),(60,.08,.4),old])['kind'],'down')
        self.assertEqual(law.observe(40,.6,[high,low,(64,-.1,.111)])['status'],'released')
        self.assertEqual(law.observe(40,.6,[low,old,high,(69,-.2,.4)])['status'],'other')
        self.assertEqual(law.observe(40,.6,[low,high,(70,-.2,.4)])['status'],'other')
        self.assertTrue(law.observe(40,.6,[high,(60,-.03,.41)])['early'])

    def test_exclude(self):
        low=(60,0.,.41)
        high=(67,.080,.24)
        for bad in ([low], [low,high,(64,.01,.3)], [low,high,(60,-.2,.04)],
                    [low,(60,.09,.29)],[(60,0.,.11),high],[low,(74,.1,.3)],
                    [low,(67,.25,.4)],[(44,0.,.41),high]):
            self.assertIsNone(law.observe(40,.6,bad))
        self.assertIsNone(law.observe(40,.14,[low,high]))
        with self.assertRaises(ValueError):
            law.observe(40,.5,[low,(67,.23,.1)])

    def test_prediction(self):
        past=[(2,2,'compact',0.),(7,3,'up',.16),(8,3,'irregular',.09)]
        def forecast(notes,memory,mode='combined'):
            return law.predict(40,notes,[64],1.,.72,True,10,memory,mode=mode)
        p=forecast([60,67],past)
        self.assertFalse(p['automatic'])
        self.assertAlmostEqual(sum(p['probabilities'].values()),1.)
        self.assertEqual(p,forecast([67,60],past))
        self.assertNotEqual(p,forecast([67,60],past[1:]))
        self.assertEqual(forecast([60,67],past,'combined_recent'),
                         forecast([60,67],past[1:],'combined_recent'))
        for bad in (past[::-1],past+[past[-1]],past+[(10,2,'up',.16)],
                    [(1,2,'irregular',.08)],[(2,2,'up',.01)]):
            with self.assertRaises(ValueError):
                forecast([60,67],bad)

    def test_publication(self):
        metrics=read('metrics.json')
        for key,file in [('extraction','extract.py'),('law','pairs25.py'),('fit','learn.py'),
                         ('weights','pairs25.json'),('plan','PLAN.md'),('inventory','inventory.json')]:
            self.assertEqual(metrics['frozen'][key],sha256((HERE/file).read_bytes()).hexdigest())
        self.assertFalse(metrics['gates']['inner']['conditions']['foreign'])
        self.assertFalse(metrics['gates']['inner']['directions']['up']['support'])
        self.assertFalse(metrics['gates']['inner']['directions']['down']['support'])
        self.assertFalse(law.fitted()['automatic'])
        self.assertEqual(metrics['shared']['pooled']['inner']['counts'],dict(compact=108,up=3))
        self.assertEqual(read('replay.json')['uncomplicated']['inner'],{})

    def test_parity(self):
        import extract
        rows,stream,report=extract.extract()
        self.assertEqual(json.loads(json.dumps(report)),read('inventory.json'))
        self.assertEqual(len(rows),2113)
        self.assertEqual(sum(n==3 for series in stream.values() for i,n,k,w in series),5706)
        self.assertTrue(all(len(set(i for i,n,k,w in series))==len(series) for series in stream.values()))
        # Recover the score-weighted held log loss independently via the public predictor.
        import math
        from collections import defaultdict
        from statistics import mean
        by_take=defaultdict(list)
        for r in rows:
            w,p,t=r['tag']
            if w<=3:
                continue
            _,q,period,strong,lo,delta,width,any_old,inside,multiple=r['x']
            low=round(lo*12+60)
            bass=low-round(delta*12+15)
            high=low+round(width*6+6)
            old=([low+1] if inside else [high-1,low] if multiple else [low] if any_old else [])
            prefix=[v for v in stream[r['tag']] if v[0]<r['i']]
            result=law.predict(bass,[low,high],old,2**q,2**period,bool(strong),r['i'],prefix)
            by_take[r['tag']].append(-math.log(result['probabilities'][law.KINDS[r['y']]]))
        players=defaultdict(list)
        works=defaultdict(list)
        for (w,p,t),items in by_take.items():
            players[w,p].append(mean(items))
        for (w,p),items in players.items():
            works[w].append(mean(items))
        for w,items in works.items():
            expected=read('metrics.json')['shared'][str(w)]['all']['scores']['combined']['loss']
            self.assertEqual(round(mean(items),7),expected)


if __name__=='__main__':
    unittest.main()
