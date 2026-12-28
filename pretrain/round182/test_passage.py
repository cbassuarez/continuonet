"""Focused checks against the local parent solver."""
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
folder=HERE.parents[1]/'local/round181'
if not folder.exists():
    folder=HERE.parent/'fit181/seal181'
parent=folder/json.loads((folder/'candidate.json').read_bytes())['source']
sys.path[:0]=[str(HERE),str(parent)]
import passage182 as p


def wave():
    keys=[60,64,67,64,60,55,60,64,67,64,60,55,60,64,67,64,60]
    times=[100*j for j in range(len(keys))]
    flow=dict(times=times,pitches=keys,draws62=[],extra62=[],ring66=[])
    touch={pair:f for pair,f in zip(zip(times,keys),[1,3,5,3,2,1,2,3,5,3,2,1,2,3,5,3,1])}
    ends={(t,m):t+140 for t,m in zip(times,keys)}
    return flow,dict(t=0,d=2,beat=0),touch,ends


def step(fingers,breath):
    keys=[60,62,64,65]
    times=[0,200,320,440]
    spec=dict(keys=keys,onsets=times,ends=[145 if breath else 213,333,453,580])
    hand=[dict(tick=t,pitch=m,finger=f,hand='R') for t,m,f in zip(times,keys,fingers)]
    return p.fingered(hand,spec)


class Tests(unittest.TestCase):
    def test_pulse(self):
        args=wave()
        shifts=p.curves(*args,960000,960)
        self.assertTrue(shifts)
        self.assertNotEqual(shifts,p.curves(*args,960000,1440))
        self.assertFalse({0,100,1300,1400,1500,1600}.intersection(shifts))
        at=[shifts.get(t,t) for t in args[0]['times']]
        self.assertTrue(all(64<=b-a<=236 for a,b in zip(at,at[1:])))
        self.assertTrue(all(b-a>=150 for a,b in zip(at,at[2:])))
        self.assertTrue(all(abs(t-u)<=38 for t,u in shifts.items()))

    def test_reservations(self):
        f,s,h,e=wave()
        f.update(ring66=[dict(index=7)],extra62=[(900,55)],draws62=[(1100,0)])
        self.assertFalse({500,600,700,900,1100}.intersection(p.curves(f,s,h,e,960000,960)))
        f.update(reply164=True)
        self.assertFalse(p.curves(f,s,h,e,960000,960))

    def test_overlap(self):
        f,s,h,e=wave()
        e[100,64]=211
        self.assertLessEqual(p.curves(f,s,h,e,960000,960).get(200,200),200)
        self.assertEqual(p.curves(f,s,{},e,960000,960),{})

    def test_finger_reset(self):
        self.assertTrue(step([1,2,3,4],False))
        self.assertFalse(step([4,3,4,5],False))
        self.assertTrue(step([4,3,4,5],True))
        self.assertFalse(step([3,3,5,4],True))

    def test_protected_requests(self):
        base=dict(instrument='harpsichord',round024=dict(sha256='original',florid=1),
                  voicelines=[{}],structure=[{}])
        with patch.object(p.holds,'rehearse',return_value=base),patch.object(p.holds,'preserved',return_value={'original'}):
            self.assertIs(p.rehearse(None,(),{},base,None,None),base)
        with patch.object(p.holds,'rehearse',return_value=base),patch.object(p.holds,'preserved',return_value=set()):
            for kwargs in [dict(timing='straight'),dict(stroke=dict(mode='wave')),dict(rh_options=dict(omit=[0]))]:
                self.assertIs(p.rehearse(None,(),kwargs,base,None,None),base)
            base['instrument']='organ'
            self.assertIs(p.rehearse(None,(),{},base,None,None),base)

    def test_no_active_proposal(self):
        events=[(0,600,60,'R','place',True)]
        self.assertIs(p.apply(None,0,events),events)
        self.assertIs(p.answer(None,0,events),events)


if __name__=='__main__':
    unittest.main()
