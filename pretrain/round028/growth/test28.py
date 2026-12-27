"""Synthetic chord fixtures and independent reconstruction of study checks."""
from pathlib import Path
import sys,json,unittest
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import learn28 as model
from screen28 import work
from stream28 import read_rolls
import numpy as np


def fixture(upper=False,lower=False,tie=False,grace=False):
    def head(step,staff,continue_=False,sign=False,extra=''):
        attack='<chord/>' if continue_ else ''
        art='<notations><arpeggiate/></notations>' if sign else ''
        return (f'<note>{attack}<pitch><step>{step}</step><octave>{5-staff}</octave></pitch>'
                f'<duration>4</duration><voice>{staff}</voice><staff>{staff}</staff>{art}{extra}</note>')
    return (f'<score-partwise><part><measure><attributes><divisions>1</divisions><time><beats>4</beats>'
        f'<beat-type>4</beat-type></time><staves>2</staves></attributes>'
        +('<note><grace/></note>' if grace else '')+head('C',1,sign=upper)
        +head('E',1,True,extra='<tie type="start"/>' if tie else '')+head('G',1,True)
        +'<backup><duration>4</duration></backup>'+head('C',2,sign=lower)
        +'</measure></part></score-partwise>').encode()


class Study(unittest.TestCase):
    def test_screen(self):
        r=dict(title='Piano Sonata Op. 110',song_name='NA',artist_name='Ludwig van Beethoven',
               composer_name='L. van Beethoven',subtitle='NA')
        self.assertEqual(work(r),('Beethoven','Op110'))
        for change in (dict(composer_name='L. van BeethovenArr. A'),dict(title='Op. 55',
             song_name='Piano Sonata Op. 110'),dict(subtitle='orchestral reduction')):
            self.assertIsNone(work(dict(r,**change)))

    def test_written_roll(self):
        a=read_rolls(fixture())[0][0]
        b=read_rolls(fixture(True,True))[0][0]
        self.assertEqual(a[:-2],b[:-2])
        self.assertEqual(b[-2:],[1,1])
        self.assertEqual(a[-2:],[0,0])
        self.assertTrue(model.roll28.eligible(b))
        self.assertEqual(len(model.roll28.vector(a[:-2])),len(model.roll28.KEYS))
        for arg in (dict(tie=True),dict(grace=True)):
            self.assertEqual(read_rolls(fixture(**arg))[0],[])

    def test_counts(self):
        files=model.ledger()
        self.assertFalse({f['group'] for f in files if f['split']=='train'}&
                         {f['group'] for f in files if f['split']!='train'})
        self.assertFalse({f['composer'] for f in files if f['source']!='prior' and f['split']=='train'}&
                         {f['composer'] for f in files if f['source']!='prior' and f['split']!='train'})
        self.assertFalse(any(r.get('shared_old') for r in files))
        self.assertFalse(any(r.get('held_match') for r in files if r['split']=='train'))
        source=[r for r in files if r['source']!='prior' and r['split']=='train']
        self.assertEqual((sum(r['marks'] for r in source),sum(r['signs'] for r in source)),(635,48046))
        self.assertEqual((sum(r['marked'] for r in source),sum(r['grips'] for r in source)),(114,5105))

    def test_replay(self):
        rows=model.collect([r for r in model.ledger() if r['source']!='prior' and r['split']=='train'])
        x=model.matrix(rows)
        w=model.fit(rows,x,'full')
        self.assertTrue(np.allclose(w,model.roll28.load(),atol=1e-10,rtol=1e-10))
        self.assertTrue(np.allclose([model.roll28.score(a[:-2]) for _,a in rows],model.sigmoid(x@w)))

    def test_prior_and_controls(self):
        from stream28 import old
        prior=json.loads((old.HERE/'results.json').read_bytes())['sets']
        updated=json.loads((HERE/'signs.json').read_bytes())
        for k,v in prior.items():
            if k=='train':
                continue
            actual=updated['sets'][k]['scores']['old']
            self.assertEqual(actual['loss'],v['mark']['full']['loss'])
            self.assertEqual(actual['positive'],v['mark']['full']['marked'])
            self.assertLess(abs(2*actual['brier']-v['mark']['full']['brier']),1.6e-7)
        self.assertEqual(updated['passed_held'],['Schumann'])
        self.assertFalse(updated['passed_earlier'])
        self.assertFalse(json.loads((HERE/'rolls.json').read_bytes())['gate']['passed'])
        r=json.loads((HERE/'sensitivity.json').read_bytes())['sign']['conditioned_shuffle']
        self.assertEqual((r['repeats'],r['at_least_as_good']),(32,0))


if __name__=='__main__':
    unittest.main()
