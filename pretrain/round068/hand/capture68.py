"""Reissue the R067 calls and retain both hands for every ending."""
from pathlib import Path
import sys,json,gzip
from collections import Counter
D=Path(__file__).resolve().parent
PRE=D.parents[1]
L=PRE.parent/'local/round068/hand'
sys.path.insert(0,str(PRE/'round067/hand'))
import capture67 as parent
from capture67 import earlier,pan,cells,jobs,keys,coverage,spec,delta
def path(v,k):
    return L/(spec(v)['source']+'-'+k+'.json.gz')
def stamp(v,k):
    return dict(panel=k,method=pan.sha(Path(__file__).read_bytes()),archive=spec(v)['after_sha256'],
                engine=pan.sha(Path(pan.__file__).read_bytes()),inputs=pan.fp(list(jobs(k))))
def get(v,k):
    if v=='067':return parent.get(v,k)
    bundle=json.loads(gzip.decompress(path(v,k).read_bytes()))
    assert bundle['stamp']==stamp(v,k)
    return bundle['rows']
def run(v,k):
    assert v=='068' and k in keys
    old=parent.get('067',k)
    earlier.init(v)
    import reader
    assert reader.chains is getattr(reader,'round'+v)
    counts=Counter()
    data=[]
    for (i,arm,cfg),a in zip(jobs(k),old,strict=True):
        assert (i,arm)==(a['i'],a['arm'])
        r=pan.capture(cfg)
        r.update(i=i,arm=arm)
        counts['calls']+=1
        if 'error'in r:
            counts['refused']+=1
            print('error',k,i,arm,str(r)[:120],flush=True)
        else:
            diff=a['raw']!=r['raw']
            if diff:print('change',k,i,arm,r['trace'].get('wanted_end'),(r['trace'].get('ending')or{}).get('mode'),flush=True)
            counts['changed']+=diff
            counts['roll']+=bool(r['trace'].get('roll'))
            counts['ending']+=bool(r['trace'].get('ending'))
            if not (diff or r.get('issues')or r['trace'].get('wanted_end')or r['trace'].get('roll')or k=='long'):
                r={k:v for k,v in r.items()if k not in ('slots','lines','rows','tempo','motions')}
        data.append(r)
        if len(data)%80==0:print(k,i,arm,counts,flush=True)
    earlier.write(path(v,k),dict(stamp=stamp(v,k),rows=data))
    print('done',v,k,counts,flush=True)
if __name__=='__main__':
    for key in sys.argv[2:]or keys:run(sys.argv[1],key)
