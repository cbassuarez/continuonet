"""Capture primary reader results. Isolate older and newer readers in different processes."""
from pathlib import Path
from collections import Counter
import sys,json,gzip
D=Path(__file__).resolve().parent
PRE=D.parents[1];L=PRE.parent/'local/round062/motion'
sys.path.insert(0,str(PRE/'round060/long'))
import long60 as pan

def jobs(panel):
    base=list(pan.jobs())
    if panel=='long':yield from base;return
    if panel=='ordinary':
        for i,arm,cfg in base:
            if arm=='ordinary' and i%2==0:
                for seed in range(622000,622032):
                    yield i,str(seed),dict(cfg,seed=seed)
        return
    raise ValueError(panel)

def write(path,payload):
    path.parent.mkdir(exist_ok=True,parents=True)
    raw=pan.encode(payload)
    target=path.with_suffix('.tmp')
    target.write_bytes(gzip.compress(raw,mtime=0,compresslevel=4))
    target.replace(path)

def path(ver,panel):
    spec=json.loads((PRE/('round'+ver)/'candidate.json').read_bytes())
    return L/(spec['source']+'-'+panel+'.json.gz')

def recover(ver,panel):
    raw=json.loads(gzip.decompress(path(ver,panel).read_bytes()))
    spec=json.loads((PRE/('round'+ver)/'candidate.json').read_bytes())
    assert raw['seal']==spec['after_sha256'] and raw['jobs']==pan.fp(list(jobs(panel)))
    assert raw['method']==pan.sha(Path(__file__).read_bytes())
    return raw['rows']

def init(ver):
    spec=json.loads((PRE/('round'+ver)/'candidate.json').read_bytes())
    player=L.parents[1]/('round'+ver)/spec['source']
    pan.check(player.with_suffix('.zip'),spec['after_sha256'])
    pan.init(player)
    return spec

def capture(ver,panel):
    spec=init(ver)
    trials=list(jobs(panel))
    samples=[];stats=Counter()
    for n,(i,arm,cfg)in enumerate(trials):
        ans=pan.capture(cfg)
        ans.update(i=i,arm=arm)
        tr=ans.get('trace',{})
        if 'error'in ans:stats['errors']+=1
        if 'roll'in tr:
            stats['roll']+=1
            stats['joined']+=tr['roll'].get('joined',0)
            stats['changed']+=int(tr['roll'].get('joined',0)>0)
        if 'ending'in tr:stats['ending']+=1
        if ans.get('issues'):stats['issues']+=1
        if panel=='ordinary' and 'roll'not in tr:
            ans={k:v for k,v in ans.items()if k in ('error','reason','raw','trace','issues','i','arm','real','support','registration','bass','prior')}
        samples.append(ans)
        if n%40==0:print(n,stats,flush=True)
    data=dict(rows=samples,seal=spec['after_sha256'],jobs=pan.fp(trials),method=pan.sha(Path(__file__).read_bytes()))
    write(path(ver,panel),data)
    print(ver,panel,stats)
if __name__=='__main__':capture(*sys.argv[1:])
