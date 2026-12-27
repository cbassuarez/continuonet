"""Reconcile the compact records without any player calls."""
from pathlib import Path
import sys,json,unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
from pins import HERE,check,digest,schedule

class Rival(unittest.TestCase):
    def setUp(self):
        self.trace=json.loads((HERE/'trace.json').read_bytes())
        self.results=json.loads((HERE/'results.json').read_bytes())

    def test_schedule(self):
        seed_file=HERE/'seeds.json'
        self.assertEqual(digest(seed_file),self.results['seeds'])
        choices=schedule(check())
        self.assertEqual(json.loads(seed_file.read_bytes())['schedule'],choices)
        for arm,rows in self.trace.items():
            self.assertEqual([r['index'] for r in rows],list(range(48)))
            for i,row in enumerate(rows):
                for n,job in enumerate(row['jobs']):
                    offered=choices[i][n] if arm=='rival' else choices[i][n][:1]
                    self.assertEqual([o['seed'] for o in job],offered[:len(job)])
                    self.assertFalse(any(o['accepted'] for o in job[:-1]))
                    if not job[-1]['accepted']:
                        self.assertEqual(len(job),len(offered))
                        self.assertEqual(n+1,len(row['jobs']))

    def test_commitments(self):
        for arm,rows in self.trace.items():
            accepted=proposals=sevenths=0
            for row in rows:
                owed=0
                for n,job in enumerate(row['jobs']):
                    for o in job:
                        proposals+=1+len(o.get('refusals',()))+int(o.get('support',False))
                    o=job[-1]
                    if o['accepted']:
                        self.assertTrue(o['complete'])
                        self.assertEqual(owed,o['resolved'])
                        self.assertLessEqual(o['wait'],80)
                        if n:
                            self.assertGreaterEqual(o['gap'],o['wait'])
                        else:
                            self.assertIsNone(o['gap'])
                        owed=o['owed']
                        accepted+=1
                        sevenths+=len(o['arrivals'])
                        if n==2:
                            self.assertEqual(owed,0)
            s=self.results[arm]['all']
            self.assertEqual(accepted,s['accepted'])
            self.assertEqual(proposals,s['proposals'])
            self.assertEqual(sevenths,sum(s['arrivals'].values()))

    def test_intersection(self):
        same=0
        for a,b in zip(self.trace['rival'],self.trace['planner'],strict=True):
            for n,offers in enumerate(a['jobs']):
                self.assertEqual(offers[0]['sha'],b['jobs'][n][0]['original'])
                if n and a['jobs'][n-1][-1]['state']==b['jobs'][n-1][-1]['state']:
                    same+=1
                for o in offers:
                    self.assertEqual(o['arrivals'],b['jobs'][n][0]['arrivals'])
        self.assertEqual(same,self.results['matched']['same_incoming']['rival']['jobs'])
        winners=[]
        for limit in (1,2,3):
            winners.append(sum(len(r['jobs'])==3 and all(job[:limit][-1]['accepted'] for job in r['jobs'])
                               for r in self.trace['rival']))
        self.assertEqual(winners,[10,12,13])


if __name__=='__main__':
    unittest.main()
