"""Four keys, both thirds, disjoint seeds. Count a pair once for each seed."""
import sys,json,gzip
from pathlib import Path
from collections import Counter
import numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from capture68 import earlier,spec,pan,L,PRE
T={
    'Fm': ('F2','F2*3 | Eb2*3 | Ab2*3 | Bb2 G2:6*2 | Db2:763*3 | C2:85n3*3'),
    'Ebm':('Eb3','Eb3*3 | Db3*3 | Gb3*3 | Ab3 F3:6*2 | Cb3:763*3 | Bb2:85n3*3'),
    'Bbm':('Bb2','Bb2*3 | Ab2*3 | Db3*3 | Eb3 C3:6*2 | Gb2:763*3 | F2:85n3*3'),
    'Gm':('G2','G2*3 | F2*3 | Bb2*3 | C3 A2:6*2 | Eb2:763*3 | D2:85#3*3')}
class Panel:
    def __init__(self,key):
        self.key=key
    def jobs(self):
        finish,text=T[self.key]
        base=json.loads((PRE/'round054/trials/panel.json').read_bytes())[4]['jobs']['single']
        _,spread,moving=json.loads((PRE/'round054/close/closing54.json').read_bytes())['prior']
        left=Counter({(label,roll):5 for label in ('plain','spread','neighbor','flourish','combined')for roll in (0,1)})
        initial=6810000+list(T).index(self.key)*10000
        for seed in range(initial,initial+10000):
            u,v,w=np.random.default_rng([seed,540054]).random(3)
            val=(w-spread)/moving
            label='spread'if w<spread else 'plain'if val>=1 else'combined'if val>.74 else'flourish'if val>.38 else'neighbor'
            roll=int(.069<=u<.18 and v<.58)
            if (u>=.26 or roll)and left[label,roll]:
                left[label,roll]-=1
                for i,third in enumerate(('85#3'if self.key=='Gm'else'85n3','853')):
                    words=text.replace('85n3',third).replace('85#3',third)
                    job=dict(base,text=words,finish=finish+'*3',key=self.key,seed=seed)
                    yield i,str(seed),job,dict(label=label,roll=roll,figure='763',third=third)
            if not left.total():return
        raise AssertionError('unfilled bin')
    def header(self,v):
        return dict(key=self.key,archive=spec(v)['after_sha256'],cases=pan.fp(list(self.jobs())),
                    method=pan.sha(Path(__file__).read_bytes()),plan=pan.sha((D/'TRANSFER.md').read_bytes()),
                    engine=pan.sha(Path(pan.__file__).read_bytes()))
    def path(self,v):return L/(spec(v)['source']+'-'+self.key+'.json.gz')
    def get(self,v):
        data=json.loads(gzip.decompress(self.path(v).read_bytes()))
        assert data['stamp']==self.header(v)
        return data['rows']
    def run(self,v):
        earlier.init(v)
        counts=Counter()
        rows=[]
        for i,arm,cfg,t in self.jobs():
            r=pan.capture(cfg)
            r.update(i=i,arm=arm)
            rows.append(r)
            if 'error'in r:
                counts['error']+=1
                print(self.key,v,i,arm,r['error'],flush=True)
            else:
                support=r['support']
                counts['supported']+=int(len(support)==1 and next(iter(support.values()))[0]==('v'if i else'V'))
                counts['wanted']+=bool(r['trace'].get('wanted_end'))
                counts['ending']+=bool(r['trace'].get('ending'))
                counts['warnings']+=bool(r['issues'])
            if len(rows)%20==0:print(self.key,v,len(rows),counts,flush=True)
        assert len(rows)==100 and len({r['arm']for r in rows})==50
        earlier.write(self.path(v),dict(stamp=self.header(v),rows=rows))

if __name__=='__main__':Panel(sys.argv[2]).run(sys.argv[1])
