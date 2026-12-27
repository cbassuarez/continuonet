"""Disjoint ordinary seeds selected by intended class, before generating any music."""
from pathlib import Path
from collections import Counter
import numpy as np,sys,json,gzip
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from capture68 import pan,PRE,L,earlier,spec
def jobs():
    base=json.loads((PRE/'round054/trials/panel.json').read_bytes())[4]['jobs']['single']
    m=json.loads((PRE/'round054/close/closing54.json').read_bytes())
    _,spread,moving=m['prior']
    left=Counter({(label,roll):5 for label in ('plain','spread','neighbor','flourish','combined')for roll in (0,1)})
    seed=680000
    while left.total():
        u,v,w=np.random.default_rng([seed,540054]).random(3)
        value=(w-spread)/moving
        label='spread'if w<spread else 'plain'if value>=1 else'combined'if value>.74 else'flourish'if value>.38 else'neighbor'
        roll=int(.069<=u<.18 and v<.58)
        if (u>=.26 or roll)and left[label,roll]:
            left[label,roll]-=1
            for k,(figure,third)in enumerate([('763','85n3'),('763','853'),('63','85n3'),('63','853')]):
                text=base['text'].replace('763',figure).replace('85n3',third)
                yield k,str(seed),dict(base,text=text,seed=seed),dict(label=label,roll=roll,figure=figure,third=third)
        seed+=1
def header(v):
    return dict(archive=spec(v)['after_sha256'],cases=pan.fp(list(jobs())),method=pan.sha(Path(__file__).read_bytes()),
                plan=pan.sha((D.parent/'PLAN.md').read_bytes()),engine=pan.sha(Path(pan.__file__).read_bytes()))
def path(v):return L/(spec(v)['source']+'-later.json.gz')
def get(v):
    data=json.loads(gzip.decompress(path(v).read_bytes()))
    assert data['stamp']==header(v)
    return data['rows']
def run(v):
    panel=list(jobs())
    assert len(panel)==200 and len(set(key for i,key,cfg,t in panel))==50
    earlier.init(v)
    counts=Counter()
    rows=[]
    for i,arm,cfg,t in panel:
        r=pan.capture(cfg)
        r.update(i=i,arm=arm)
        rows.append(r)
        if 'error'in r:
            counts['error']+=1
            print(i,arm,str(r)[:125],flush=True)
        else:
            mark=r['trace']
            counts['roll']+=bool(mark.get('roll'))
            counts['ending']+=bool(mark.get('ending'))
            counts['requested']+=bool(mark.get('wanted_end'))
        if len(rows)%40==0:print(v,len(rows),counts,flush=True)
    earlier.write(path(v),dict(stamp=header(v),rows=rows))
if __name__=='__main__':run(sys.argv[1])
