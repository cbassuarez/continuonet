"""Run without access to any audio or to the corpus."""
import sys
from pathlib import Path
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
from contour84 import distance,ornament,division

trial=dict(kind='upper',keys=(67,69,67),steps=(0,1,0),bind=False,rank=1)
def pick(keys=(67,69,67),r=1,steps=(0,1,0),bind=False,kind='upper'):
    return r,dict(steps=steps),keys,bind,None,0.,kind

class Choice(unittest.TestCase):
    def test_unchanged(self):
        same=pick()
        self.assertIs(ornament(trial,[pick((60,62,60)),pick(r=2),same]),same)
    def test_transpose(self):
        nearby=pick((70,71,70),r=2)
        self.assertIs(ornament(trial,[pick((76,77,76),r=0),nearby]),nearby)
    def test_different(self):
        for err in [pick(steps=(0,-1,0)),pick(bind=True),pick(kind='trill'),pick((80,81,80)),pick((67,69))]:
            self.assertIsNone(ornament(trial,[err]))
        self.assertIsNone(ornament(None,[pick()]))
        self.assertIsNone(ornament(dict(kind='quiet'),[pick()]))
    def test_binding(self):
        tie=dict(trial,bind=True)
        self.assertIsNone(ornament(tie,[pick(r=2,bind=True),pick((60,62,60),bind=True)]))
        self.assertEqual(ornament(tie,[pick(bind=True)]),pick(bind=True))
    def test_first_choice(self):
        melody=dict(trial,kind='diminution',nominal=(1,2,3))
        p=dict(rank=1,keys=trial['keys'],bind=False,source=dict(steps=trial['steps']),attack=(1,3,4))
        self.assertEqual(division(melody,[dict(p,keys=(70,72,70)),p,dict(p,attack=(1,2,3))],0),(1,2))
        self.assertEqual(division(melody,[],2),(2,None))
        self.assertEqual(division(None,[p],1),(1,None))

if __name__=='__main__':unittest.main()
