"""Check ordinary wave selections using disjoint seeds chosen by first draw alone."""
from pathlib import Path
from collections import Counter
import numpy as np,sys,json,gzip
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from capture64 import earlier,pan,panel,spec,L
def eligible():
    seed=648000
    while True:
        u,v=np.random.default_rng([seed,540054]).random(2)
        if u<.18 and v<.58:yield seed
        seed+=1
def jobs(k):
    it=eligible()
    n=int(k.removeprefix('draw'))-1
    assert n>=0
    for _ in range(n*240):next(it)
    for i,arm,cfg in pan.jobs():
        if arm!='ordinary':continue
        for j in range(10):
            seed=next(it)
            assert all(key not in cfg for key in ('stroke','study','ending','pince'))
            yield i,str(seed),dict(cfg,seed=seed)
def filename(ver,k):return L/(spec(ver)['source']+'-'+k+'.json.gz')
def header(ver,k):
    h=pan.sha((D/'DRAW.md').read_bytes())
    assert h=='af0a3f83b5d097fd534757384bbebd81af577c78648df5b7870455238752cc04'
    return dict(plan=h,archive=spec(ver)['after_sha256'],inputs=pan.fp(list(jobs(k))),
            capture=pan.sha(Path(pan.__file__).read_bytes()),method=pan.sha(Path(__file__).read_bytes()))
def get(ver,k):
    report=json.loads(gzip.decompress(filename(ver,k).read_bytes()))
    assert report['stamp']==header(ver,k)
    return report['rows']
def run(ver,k):
    if ver=='compare':
        import audit64
        audit64.jobs=jobs
        audit64.get=get
        audit64.compare(k)
        return
    earlier.init(ver)
    import reader
    assert reader.chains is getattr(reader,'round'+ver)
    rows=[]
    summary=Counter()
    for i,arm,cfg in jobs(k):
        r=pan.capture(cfg)
        r.update(i=i,arm=arm)
        summary['calls']+=1
        if 'error'in r:summary['refusal']+=1
        if 'roll'in r.get('trace',{}):summary['roll']+=1
        if r.get('issues'):summary['warnings']+=1
        rows.append(r)
        if len(rows)%40==0:print(arm,summary,flush=True)
    assert len(set(r['arm']for r in rows))==len(rows)==240
    earlier.write(filename(ver,k),dict(stamp=header(ver,k),rows=rows))
if __name__=='__main__':run(*sys.argv[1:])
