"""Pin matched jobs, archive and capture method. Keep validation input for all changed readings."""
from pathlib import Path
from collections import Counter
from hashlib import sha256
import gzip,json,sys
D=Path(__file__).resolve().parent
PRE=D.parents[1];L=PRE.parent/'local/round064/move'
sys.path.insert(0,str(PRE/'round063/sweep'))
import panel
from panel import earlier,pan,spec

def jobs(k):
    if k=='new':
        for i,arm,cfg in pan.jobs():
            if arm=='ordinary':
                for seed in range(646200,646216):yield i,str(seed),dict(cfg,seed=seed)
    else:yield from panel.jobs(k)
def path(ver,k):return L/(spec(ver)['source']+'-'+k+'.json.gz')
def stamp(ver,k):
    return dict(method=pan.sha(Path(__file__).read_bytes()),parent=pan.sha(Path(panel.__file__).read_bytes()),
            inputs=pan.fp(list(jobs(k))),capture=pan.sha(Path(pan.__file__).read_bytes()),
            archive=spec(ver)['after_sha256'])
def get(ver,k):
    if ver=='063' and k!='new':return panel.recover(ver,k)
    data=json.loads(gzip.decompress(path(ver,k).read_bytes()))
    assert data['stamp']==stamp(ver,k)
    return data['rows']
def capture(ver,k):
    assert __debug__ and sys.dont_write_bytecode and (ver=='064'or ver=='063' and k=='new')
    earlier.init(ver)
    import reader
    assert reader.chains is getattr(reader,'round'+ver)
    rows=[]
    summary=Counter()
    for i,arm,cfg in jobs(k):
        r=pan.capture(cfg)
        r.update(i=i,arm=arm)
        summary['calls']+=1
        if 'error'in r:summary['errors']+=1
        trace=r.get('trace',{})
        if 'roll'in trace:
            summary['roll']+=1
            if ver=='064':
                for v in r['lines']:
                    f=v.get('flow54')
                    if not f or f['mode']!='wave':continue
                    summary['waves']+=1
                    summary['moved']+=f['guide64']!=f['pitches']
        elif k!='long' and not r.get('issues'):
            r={key:v for key,v in r.items() if key not in ('slots','lines','rows','tempo','motions')}
        if r.get('issues'):summary['warnings']+=1
        rows.append(r)
        if len(rows)%40==0:print(k,summary,flush=True)
    earlier.write(path(ver,k),dict(stamp=stamp(ver,k),rows=rows))
    print('done',k,summary,flush=True)
if __name__=='__main__':capture(*sys.argv[1:])
