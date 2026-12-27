"""The provisional first lift supersedes only the right key."""
from pathlib import Path
from types import SimpleNamespace
import sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
from return86 import release

class Timing(unittest.TestCase):
    def setUp(self):
        self.key=dict(a=40,off=800000,hand='R')
        self.other=dict(a=10,off=470000,hand='R')
        self.b=SimpleNamespace(keys={64:self.key,65:self.other},abs=lambda t:t*1000)
        self.act={64:self.key}
        self.seq=[(200,345,64,'R','voice-A',True),(366,438,65,'R','voice-A',True)]
    def availability(self,m=64):
        return release(self.b,self.act,64,m,self.seq)
    def test_return(self):
        self.assertEqual(self.availability(),345000)
        self.assertEqual(self.key['off'],800000)
        self.assertEqual(self.availability(65),470000)
    def test_replaced(self):
        self.b.keys[64]=dict(self.key)
        self.assertEqual(self.availability(),800000)
    def test_nonmatching(self):
        self.act={}
        self.assertEqual(self.availability(),800000)
        self.act={64:self.key};self.key['hand']='L'
        self.assertEqual(self.availability(),800000)
    def test_no_lift(self):
        self.seq.pop(0)
        self.assertEqual(self.availability(),800000)
        self.seq.clear()
        self.assertEqual(self.availability(),800000)
    def test_unheld(self):
        self.key['a']=200
        self.assertEqual(self.availability(),800000)
if __name__=='__main__':unittest.main()
