"""A single invocation of reader.chains per test. All further checks read actual contacts."""
from collections import Counter
from pathlib import Path
import json,sys,gzip
import numpy as np
D=Path(__file__).resolve().parent
PRE=D.parents[1];L=PRE.parent/'local/round069/hand'
sys.path.insert(0,str(PRE/'round068/hand'))
import capture68,contrast68,later68,transfer68
from capture68 import pan,earlier,spec
panels={**{k:None for k in capture68.keys},'contrast':contrast68,'later':later68,
        **{k:transfer68.Panel(k)for k in transfer68.T}}
def jobs(k):
    if k=='unseen':
        # Sixteen wave opportunities and four unconditioned starts on each
        # ground. Select seeds before any performance is made.
        for i,arm,cfg in pan.jobs():
            if i%2 or arm!='ordinary':continue
            count=0
            for seed in range(6900000+i*10000,6900000+(i+1)*10000):
                u,v,w=np.random.default_rng([seed,540054]).random(3)
                if count>=4 and not(u<.18 and v<.58):continue
                yield i,str(seed),dict(cfg,seed=seed)
                count+=1
                if count==20:break
            assert count==20
        return
    if panels[k] is None:yield from capture68.jobs(k)
    else:
        for i,arm,cfg,t in panels[k].jobs():yield i,arm,cfg
def path(v,k):return L/(spec(v)['source']+'-'+k+'.json.gz')
def stamp(v,k):
    return dict(archive=spec(v)['after_sha256'],calls=pan.fp(list(jobs(k))),panel=k,
                plan=pan.sha((D.parent/'PLAN.md').read_bytes()),capture=pan.sha(Path(pan.__file__).read_bytes()),
                method=pan.sha(Path(__file__).read_bytes()))
def get(v,k):
    if v=='068'and k in panels:
        return panels[k].get(v)if panels[k]else capture68.get(v,k)
    data=json.loads(gzip.decompress(path(v,k).read_bytes()))
    assert data['stamp']==stamp(v,k)
    return data['rows']
def run(v,k):
    import reader
    assert reader.chains is getattr(reader,'round'+v)
    data=[]
    counts=Counter()
    old=get('068',k) if k in panels else None
    for index,(i,arm,cfg)in enumerate(jobs(k)):
        row=pan.capture(cfg)
        row.update(i=i,arm=arm)
        if 'error'in row:counts['errors']+=1
        else:
            tr=row['trace']
            for mark in ['ending','link','roll']:counts[mark]+=bool(tr.get(mark))
            uses=sum('brush69'in a.get('flow54',{})for a in row['lines'])
            counts['brush']+=uses
            counts['warning']+=bool(row['issues'])
            if old:
                assert (i,arm)==(old[index]['i'],old[index]['arm'])
                if old[index]['raw']!=row['raw']:
                    counts['changes']+=1
                    print('change',k,i,arm,uses,tr.get('roll',{}).get('mode'),tr.get('ending',{}).get('mode'),flush=True)
        data.append(row)
        if len(data)%100==0:print(v,k,len(data),counts,flush=True)
    earlier.write(path(v,k),dict(stamp=stamp(v,k),rows=data))
    print('complete',v,k,len(data),counts,flush=True)
if __name__=='__main__':
    version=sys.argv[1]
    earlier.init(version)
    for name in sys.argv[2:]:run(version,name)
