"""Exercise the proposal layer with synthetic contacts and timing statistics."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

here = Path(__file__).resolve().parent
sys.path[:0] = [str(here), str(here.parent / 'round176')]
import gesture
sys.modules['gesture176'] = gesture
import context179 as c

PARAMS = dict(quick=[.08,.05,.12,-.1,.02,.1,.06],
              gather=[.32,.2,.33,-.14,.01,0,.10], pace=.08, contrast=.2)
BASE = dict(meter=(3,4), beat=0, style='chaconne', school='diruta', florid=.75,
            quarter=.8, instrument='harpsichord', prior=2, moving=0, held=1)


def trill(n=9, gap=120, lift=15, interval=2, end=2500):
    return [(i*gap, (i+1)*gap-lift if i<n-1 else end,
             64+interval*(i%2), 'practice', 'R', 3, 0, 2880, 960000)
            for i in range(n)]


class Shape(unittest.TestCase):
    def setUp(self):
        model = patch.object(c, 'prior', return_value=PARAMS)
        model.start()
        self.addCleanup(model.stop)

    def test_span(self):
        for rate in (92,101,119,152):
            row = trill(gap=rate)
            choices = list(c.shapes(row, BASE))
            self.assertTrue(choices)
            for played in choices:
                self.assertEqual(row[0][0], played[0][0])
                self.assertEqual(row[-1], played[-1])
                self.assertEqual((len(played)-len(row)) % 2, 0)
                for i, (a,b,*meta) in enumerate(played):
                    self.assertGreaterEqual(b-a,36)
                    self.assertEqual(tuple(meta), row[i%2][2:])
                gaps = [b[0]-a[0] for a,b in zip(played,played[1:])]
                self.assertTrue(all(a+b>=147 for a,b in zip(gaps,gaps[1:])))
                self.assertLess(sum(gaps[-2:]),.91*sum(gaps[:2]))

    def test_short_gesture(self):
        row = trill(3, gap=137)
        q = next(c.shapes(row, dict(BASE,quarter=1.,meter=(4,4))))
        self.assertEqual(len(q),7)
        self.assertGreater(q[-1][0],row[-1][0])
        self.assertEqual(q[-1][1:],row[-1][1:])
        self.assertFalse(list(c.shapes(trill(3,gap=65,end=160),BASE)))

    def test_travel(self):
        row = trill(gap=161,lift=35)
        q = next(c.shapes(row, dict(BASE,style='passacaille')))
        self.assertEqual(len(q),5)
        self.assertEqual(q[-1],row[-1])
        self.assertGreater(q[0][1],600)
        for a,b in zip(q,q[1:]):
            self.assertGreaterEqual(b[0]-a[0],120)
            self.assertEqual(b[0]-a[1],35)

    def test_context(self):
        def proposal(**kwargs):
            return next(c.shapes(trill(),dict(BASE,**kwargs)))
        before = proposal()
        for changed in [dict(style='passacaille'),dict(meter=(6,8)),
                        dict(moving=3, prior=8),dict(beat=1.5)]:
            q = proposal(**changed)
            self.assertNotEqual(q,before)
            self.assertEqual(q[-1],before[-1])
        self.assertEqual(proposal(),before)

    def test_abstain(self):
        mixed = trill()
        mixed[2] = (*mixed[2][:4],'L',*mixed[2][5:])
        for row in (mixed,trill(interval=3),trill(interval=0),trill(gap=30),
                    trill(7),trill(lift=-1),trill(end=960)):
            self.assertFalse(list(c.shapes(row,BASE)))


if __name__ == '__main__':
    unittest.main()
