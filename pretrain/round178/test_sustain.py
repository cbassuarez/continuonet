"""Synthetic checks for lasso containment and repeated-key timing."""
from pathlib import Path
import sys
import unittest

here = Path(__file__).resolve().parent
sys.path[:0] = [str(here), str(here.parent / 'round176')]
import gesture
sys.modules['gesture176'] = gesture
import sustain178 as s
import seal


def trill(n=9, gap=120, lift=15, interval=2):
    return [(i*gap, (i+1)*gap-lift if i<n-1 else 2500,
             64 + interval * (i % 2), 'practice', 'R', 3, 0, 2880, 960000)
            for i in range(n)]


class Sustained(unittest.TestCase):
    def test_same_span(self):
        for rate in (92,101,119,152):
            row = trill(gap=rate)
            choices = list(s.shapes(row))
            self.assertTrue(choices)
            for played in choices:
                self.assertEqual(row[0][0], played[0][0])
                self.assertEqual(row[-1], played[-1])
                self.assertGreaterEqual(len(played), len(row))
                self.assertEqual((len(played)-len(row)) % 2, 0)
                for i, (a,b,*meta) in enumerate(played):
                    self.assertGreaterEqual(b-a,36)
                    self.assertEqual(tuple(meta), row[i%2][2:])
                gaps = [b[0]-a[0] for a,b in zip(played,played[1:])]
                self.assertTrue(all(a+b>=148 for a,b in zip(gaps,gaps[1:])))
                self.assertLess(gaps[-1],gaps[-2])
                self.assertLess(gaps[-2],gaps[-3])

    def test_whole_pairs_only(self):
        self.assertGreater(len(next(s.shapes(trill(gap=120)))),9)
        self.assertEqual(len(next(s.shapes(trill(gap=92)))),9)
        bite = trill(3, gap=137)
        q = next(s.shapes(bite))
        self.assertEqual(len(q),3)
        self.assertEqual(q[-1],bite[-1])
        self.assertGreater(q[0][1],120)

    def test_thumb_travel(self):
        row = trill(gap=161,lift=35)
        q = next(s.shapes(row))
        self.assertEqual(len(q),11)
        for a,b in zip(q,q[1:]):
            self.assertGreaterEqual(b[0]-a[0],120)
            self.assertEqual(b[0]-a[1],35)

    def test_abstain(self):
        for row in (trill(interval=3),trill(interval=0),trill(gap=60),trill(7),trill(lift=-1)):
            self.assertFalse(list(s.shapes(row)))

    def test_access(self):
        parent = b'{"regions":{"one":[]}}'
        for guess in (b'{"regions":{"two":[]}}', b'{"w":[],"regions":{"one":[]}}'):
            with self.assertRaises(ValueError):
                seal.validate(parent,guess)


if __name__ == '__main__':
    unittest.main()
