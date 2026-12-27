"""Check guard boundaries, transfer pinning and the real locked reader entry."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace as Box
from unittest.mock import patch
import sys
import unittest
from importlib.util import module_from_spec, spec_from_file_location

HERE=Path(__file__).resolve().parent
# The native player imports its own verify module.
spec=spec_from_file_location('checks25',HERE/'verify.py')
sys.modules['checks25']=module_from_spec(spec)
spec.loader.exec_module(sys.modules['checks25'])
from checks25 import (reader,api,confirm,development,controls,read,digest,lock,state,
                      sha256,keyaudit,OUT)


def scene():
    note=dict(a=1050,u=2000,m=72,hand='R',i=0,kind='place')
    kb=Box(notes=[note],ticks=lambda t:round(1000*t),sec=lambda x:x/1000.)
    env=Box(enter=[set(),set()],leave=[{79},set()],carry=[set(),{79}],
            path=[(72,77,79),(71,74,79)])
    return Box(log=[dict(action='base')],kb=kb,a=1000,b=2000,env=env,order15={})


class Anticipation(unittest.TestCase):
    def test_release(self):
        r=scene()
        self.assertEqual(api.orders(r,0,{}),{(0,1050,72):1965})
        r.kb.notes[0].update(kind='spread',m=77)
        self.assertEqual(api.orders(r,0,{}),{(0,1050,77):1955})
        r.kb.notes[0].update(a=1880)
        self.assertEqual(api.orders(r,0,{}),{})

    def test_protections(self):
        for n in (dict(m=79),dict(kind='strand'),dict(kind='resolution'),dict(hand='L'),
                  dict(i=2),dict(u=1980),dict(a=940)):
            r=scene()
            r.kb.notes[0].update(n)
            self.assertEqual(api.orders(r,0,{}),{})
        for key in ('enter','leave','carry'):
            r=scene()
            getattr(r.env,key)[0].add(72)
            self.assertEqual(api.orders(r,0,{}),{})
        r=scene()
        r.order15[(0,1050,72)]=1700
        self.assertEqual(api.orders(r,0,{}),{})
        for q in (dict(action='bind'),dict(handoff={'release':1200})):
            r=scene()
            r.log[0].update(q)
            self.assertEqual(api.orders(r,0,{}),{})

    def test_committed_transfer(self):
        r=scene()
        r.kb.notes[0].update(a=700,i=-1)
        self.assertEqual(api.orders(r,0,{(700,72):1990}),{(0,700,72):1990})
        for key in (1000,2000,2010):
            self.assertEqual(api.orders(r,0,{(700,72):key}),{})
        n=dict(tick=700,end=1990,track=2,pitch=72,finger=2,
               transfer=dict(start=902,end=942,fingers=[2,3]))
        p=dict(fingering=dict(assignments=[n]))
        fixed=deepcopy(api.commitments(p,1000))
        n['end']=1991
        self.assertNotEqual(api.commitments(p,1000),fixed)
        n['end']=1990
        n['transfer']['start']+=1
        self.assertNotEqual(api.commitments(p,1000),fixed)

    def test_eligibility(self):
        t=dict(family='retained-seventh',slot=0,event=1,faults=['held seventh'])
        rec=dict(source='a',declined='Earlier fingers required',event=1)
        trace=dict(sha256='a',mode='cadence',details=dict(approaches=[t]),arrival24=rec)
        p=dict(structure=[{},{}],round022=trace)
        self.assertIs(api.opportunity(p),t)
        for delta in (dict(mode='reference'),dict(sha256='b'),dict(arrival24={}),
                      dict(arrival24=dict(rec,declined='Changed earlier attack'))):
            self.assertIsNone(api.opportunity(dict(p,round022=dict(trace,**delta))))
        self.assertIsNone(api.opportunity(dict(p,structure=[{},{},{}])))
        t['faults']=[]
        self.assertIsNone(api.opportunity(p))

    def test_readback(self):
        expected=read(HERE/'frozen.json')
        self.assertTrue(all(expected[k]==v for k,v in lock().items()))
        for row in expected['dev']:
            decoded=[]
            for name in ('source','result'):
                midi=(OUT/(row[name]+'.mid')).read_bytes()
                self.assertEqual(sha256(midi).hexdigest(),row[name])
                decoded.append(keyaudit.decode(midi))
            self.assertEqual(decoded[0][1:],decoded[1][1:])
            self.assertNotEqual(decoded[0][0],decoded[1][0])
        evaluation=read(HERE/'checks.json')
        self.assertEqual(evaluation['frozen'],digest(HERE/'frozen.json'))
        for group in ('old','controls','new'):
            for r in evaluation[group]['readings']:
                if 'old_decline' not in r:
                    self.assertEqual(r['source']!=r['result'],r['changed'])
                    self.assertFalse(r['changed'] and not r['eligible'])

    def test_supplemental_locks(self):
        for name in ('geometry','pressure'):
            data=read(HERE/(name+'.json'))
            self.assertEqual(data['code'],digest(HERE/(name+'.py')))
            self.assertEqual(data['spec'],digest(HERE/(name.upper()+'.md')))
            self.assertEqual(data['frozen'],digest(HERE/'frozen.json'))
        self.assertEqual(read(HERE/'geometry.json')['summary'],dict(repaired=240,no_room=48))
        panel=read(HERE/'pressure.json')
        self.assertEqual(panel['summary']['old_ok'],96)
        self.assertEqual(sum(v['new_only'] for v in panel['dev_ablations']),6)
        self.assertEqual(sum(v['transfer_only'] for v in panel['dev_ablations']),1)
        self.assertTrue(all(v['source']==v['result'] for v in panel['readings']))

    def test_reader(self):
        expected=read(HERE/'frozen.json')['dev']
        before=state()
        with patch.object(reader,'initial',api.initial):
            for idx in (0,1,4):
                _,quality,cfg=list(development())[idx]
                p=reader.chains(**cfg)
                self.assertEqual(confirm(p,quality),[])
                self.assertEqual(sha256(reader.verified24(p)).hexdigest(),expected[idx]['result'])
                self.assertTrue(p['round024']['anticipate25']['selected'])
            _,_,ordinary=next(controls())
            p=reader.chains(**ordinary)
            self.assertNotIn('anticipate25',p['round024'])
        self.assertEqual(before,state())
        self.assertEqual(reader.verified24(reader.chains(**ordinary)),reader.verified24(p))


if __name__=='__main__':
    unittest.main()
