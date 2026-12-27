"""Synthetic event predicates only. No corpus material."""
import unittest
from measure import terminal

class Check(unittest.TestCase):
    def contacts(self,*values):
        base=(36,0.,1.75)
        return terminal([base,*[(p,t/1000,d/1000) for p,t,d in values]],0,{0,4,7})

    def test_hold_is_not_an_attack(self):
        r=self.contacts((60,0,1900),(64,0,1900),(67,0,1900))
        self.assertEqual((r['label'],r['hold'],r['past240'],r['late_motion']),('compact',1900.,False,False))
        self.assertTrue(r['strict_full'])
        self.assertEqual(r['full'],1750.)

    def test_late_arpeggiation(self):
        r=self.contacts((60,50,1500),(64,200,1500),(67,500,1500))
        self.assertTrue(r['late_spread'] and r['free_up3'])
        self.assertFalse(r['late_motion'] or r['repeated'] or r['past500'])

    def test_chord_order_is_not_a_return(self):
        r=self.contacts((60,90,300),(62,90,150),(60,280,250))
        self.assertTrue(r['repeat_late'])
        self.assertFalse(r['return'])

    def test_restrike_is_not_a_turn(self):
        r=self.contacts((60,90,40),(60,350,450))
        self.assertTrue(r['repeated'])
        self.assertFalse(r['return'] or r['figure'] or r['late_spread'])

    def test_neighbor(self):
        r=self.contacts((60,90,70),(61,180,80),(60,280,500))
        self.assertTrue(r['return_late'] and r['late_motion'])
        self.assertFalse(r['figure'] or r['late_stack'])

    def test_bass_only(self):
        r=self.contacts((36,480,480))
        self.assertTrue(r['bass_repeat'])
        self.assertEqual(r['label'],'no_upper')
        self.assertFalse(r['strict_full'] or r['past240'])

if __name__=='__main__':unittest.main()
