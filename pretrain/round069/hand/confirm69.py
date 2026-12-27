"""Measure a fixed player on seeds outside all development strata."""
import sys,json,gzip
from pathlib import Path
from collections import Counter
import numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
import panel69 as old
from panel69 import L,pan,earlier,spec,transfer68
def jobs():
    for number,base in enumerate([*(next(c for i,a,c in old.jobs('ordinary')if i==j)for j in range(0,24,2)),
                               *(next(c for i,a,c in old.jobs(key))for key in transfer68.T)]):
        needed=Counter(neighbor=5,repeat=5,simple=10)
        low=7200000+number*10000
        for seed in range(low,low+10000):
            u,v,w=np.random.default_rng([seed,540054]).random(3)
            if v>=.58 or u>=.18:continue
            label='neighbor' if u<.035 else 'repeat' if u<.069 else 'simple'
            if not needed[label]:continue
            needed[label]-=1
            cfg=dict(base,seed=seed)
            if number>=12 and needed.total()%2:cfg['text']=cfg['text'].replace('85n3','853').replace('85#3','853')
            yield number,str(seed),cfg
            if not needed.total():break
        assert not needed.total()
def stamp(v):
    return dict(archive=spec(v)['after_sha256'],plan=pan.sha((D/'TRANSFER.md').read_bytes()),cases=pan.fp(list(jobs())),
        engine=pan.sha(Path(pan.__file__).read_bytes()),method=pan.sha(Path(__file__).read_bytes()))
def path(v,half):return L/('confirm-'+spec(v)['source']+'-'+str(half)+'.json.gz')
def get(v):
    result=[]
    for batch in range(2):
        data=json.loads(gzip.decompress(path(v,batch).read_bytes()))
        assert data['stamp']==stamp(v)and len(data['rows'])==160
        result+=data['rows']
    assert [(r['i'],r['arm']) for r in result]==[(i,a) for i,a,c in jobs()]
    return result
def run(v,half):
    earlier.init(v)
    counts=Counter();rows=[]
    for index,(i,arm,cfg)in enumerate(jobs()):
        if index//160!=half:continue
        row=pan.capture(cfg)
        row.update(i=i,arm=arm)
        rows.append(row)
        counts['warning']+=bool(row.get('issues'))
        counts['error']+=int('error'in row)
        counts['roll']+=bool(row.get('trace',{}).get('roll'))
        counts['brush']+=sum('brush69'in u.get('flow54',{})for u in row.get('lines',[]))
        if len(rows)%40==0:print(v,half,len(rows),counts,flush=True)
    earlier.write(path(v,half),dict(rows=rows,stamp=stamp(v)))
if __name__=='__main__':run(sys.argv[1],int(sys.argv[2]))
