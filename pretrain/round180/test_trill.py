"""Synthetic checks for short returns, overlapping neighbors, and replay."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import trill180 as t
from fit180 import estimate

RULE = dict(bounds=[54,120,200,278,375,462],pace=77.,closing=134.,run=3)
HARPSICHORD = dict(instrument='harpsichord')


def gesture(step=90, pitch=60, gap=15):
    return [(step*i,step*(i+1)-gap if i<6 else 1800, pitch+2*(i%2),
             'practice','R',1,0,1920,960000) for i in range(7)]


def shifted(trial,offset=0):
    return [(x+offset,y+offset,p,2) for x,y,p,*_ in trial]


def returns(score):
    played=[(a*t.MS,b*t.MS,m,h) for a,b,m,h in score]
    return t.authorized(played,960,score)


class Trill(unittest.TestCase):
    def setUp(self):
        self.parent=gesture()
        self.trial=t.propose(self.parent,HARPSICHORD,RULE)
        self.token=t.permit(self.trial,RULE)
        self.assertTrue(self.token)
        mock=patch.object(t,'model',return_value={'limits':RULE,'permits':[self.token]})
        mock.start()
        self.addCleanup(mock.stop)

    def test_estimate(self):
        x=[[100,100,80,80,60,60]]*2
        y=[[110,110,90,90,70,70]]*2
        rule,lower=estimate([x*5,y])
        self.assertEqual(rule['closing'],130)
        self.assertEqual(lower[1],130)
        self.assertEqual(rule['pace'],85)
        self.assertEqual(rule['bounds'][-1],510)
        with self.assertRaises(ValueError):
            estimate([x,[[80,65,64]]])

    def test_short_burst_only(self):
        self.assertTrue(t.sustainable([0,69,133],RULE))
        self.assertFalse(t.sustainable([0,59,119],RULE))
        self.assertFalse(t.sustainable([0,69,133,202,268],RULE))
        self.assertFalse(t.sustainable([0,100,200,269,333,402,466],RULE))
        self.assertFalse(t.sustainable(list(range(0,711,75)),RULE))
        self.assertTrue(t.sustainable(list(range(0,811,81)),RULE))

    def test_hold_and_reset(self):
        q=t.select(self.parent,HARPSICHORD)
        self.assertEqual(q,self.trial)
        self.assertEqual(q[0][0],self.parent[0][0])
        self.assertEqual(q[-1],self.parent[-1])
        self.assertEqual([n[2:] for n in q],[n[2:] for n in self.parent])
        self.assertTrue(all(0<x[1]-y[0]<=30 for x,y in zip(q,q[1:])))
        self.assertTrue(all(y[0]-x[1]>=54 for x,y in zip(q,q[2:])))
        self.assertLess(q[-1][0]-q[-3][0],145)

    def test_not_general_permission(self):
        for row in [gesture(gap=35),gesture(pitch=65),gesture(step=67)]:
            self.assertEqual(t.select(row,HARPSICHORD),row)
        self.assertIs(t.select(self.parent,dict(instrument='organ')),self.parent)
        for j,replacement in [(2,63),(4,'L'),(3,'bass')]:
            odd=gesture()
            r=list(odd[1])
            r[j]=replacement
            odd[1]=tuple(r)
            self.assertIs(t.propose(odd,HARPSICHORD,RULE),odd)

    def test_shifted_and_tampered(self):
        score=shifted(self.trial,9000)
        self.assertEqual(len(returns(score)),5)
        self.assertFalse(returns(score[1:]))
        for k,j in [(0,0),(2,1),(-1,1),(3,2),(4,3)]:
            other=[list(r) for r in score]
            other[k][j]+=1
            self.assertFalse(returns(other))
        # A tempo change inside the final held key does not change the lift tick.
        heard=[(a*t.MS,b*t.MS,m,h) for a,b,m,h in score]
        a,b,p,h=heard[-1]
        heard[-1]=(a,b+133*t.MS,p,h)
        self.assertEqual(len(t.authorized(heard,960,score)),5)
        self.assertFalse(t.authorized(heard,480,score))

    def test_live_scope(self):
        bed=SimpleNamespace()
        a,b,m,*_=self.trial[-3]
        old={'a':a,'u':b,'hand':'R','kind':'practice'}
        now=self.trial[-1][0]
        def minimum(tick=now,pitch=m,kind='practice',hand='R'):
            return t.attack_ms(bed,old,tick,pitch,hand,kind)
        self.assertEqual(minimum(),146)
        t.arm(bed,self.trial)
        self.assertEqual(minimum(),120)
        for ms in (minimum(now+1),minimum(pitch=m+1),minimum(kind='bass'),minimum(hand='L')):
            self.assertEqual(ms,146)


if __name__=='__main__':
    unittest.main()
