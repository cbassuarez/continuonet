"""Synthetic tests. No local listener records or samples required."""
from pathlib import Path
from copy import deepcopy
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fit_lasso
import gesture as g
import seal


def performance():
    actions = [dict(i=0, kind='strand', hand='R', m=65 + i % 2,
                    on=i/8, end=(i+1)/8-.01, event=0) for i in range(9)]
    actions.insert(1, dict(actions[0], m=45, hand='L', kind='place'))
    return dict(actions=actions, structure=[dict(t=0, d=2)], instrument='harpsichord',
                trajectory=[dict(mpb=800000)], round024=dict(sha256='a' * 64))


class Groups(unittest.TestCase):
    def test_simultaneous_key_excluded(self):
        p = performance()
        ids = [0, *range(2,10)]
        rows = g.vector(p, ids)
        key = g.stamp(p)
        p['actions'][1]['m'] += 12
        self.assertEqual(rows, g.vector(p,ids))
        self.assertNotEqual(key, g.stamp(p))
        self.assertTrue(all(r[4] == 'R' for r in rows))
        choices = g.ranked(rows, [1.] * len(g.AXES), ['regular'])
        self.assertTrue(choices)
        for gain, axis, planned in choices:
            self.assertGreater(gain, 0)
            self.assertEqual(axis, 'regular')
            self.assertEqual(planned[0][0], rows[0][0])
            self.assertEqual(planned[-1][1], rows[-1][1])
            self.assertEqual([x[2:] for x in rows], [x[2:] for x in planned])

    def test_comments(self):
        x = [0] * len(g.AXES)
        a, b = g.AXES.index('regular'), g.AXES.index('pulse')
        _, offsets, _ = fit_lasso.estimate([('k', 'good', x, ['regular','pulse']),
                                            ('k', 'bad', x, [])])
        self.assertGreater(offsets[0,a], 0.)
        self.assertEqual(offsets[0,a], offsets[0,b])
        self.assertFalse(offsets[1].any())
        with self.assertRaises(ValueError):
            fit_lasso.estimate([('k', None, x, ['regular'])])

    def test_model_boundary(self):
        r = dict(ids=[0,2,3], axis='regular', axes=['regular'], offset={}, admitted=0)
        w = dict(axes=list(g.AXES), w=[1.] * len(g.AXES), compiled=True,
                 regions={'b' * 64:[r]})
        seal.validate(w)
        for other in (dict(r, ids=[3,4]), dict(r, ids=[-1]), dict(r, ids=[5,5]),
                      dict(r, ids=[5], comment='private'),
                      dict(r, ids=[6], axis='turn', axes=['turn'])):
            bad = deepcopy(w)
            bad['regions']['b' * 64].append(other)
            with self.assertRaises(ValueError):
                seal.validate(bad)


if __name__ == '__main__':
    unittest.main()
