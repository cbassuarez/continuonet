"""Sealed physical tests. One fresh draw after the archived parent panels."""
from pathlib import Path
from collections import Counter
import sys,json,gzip
D=Path(__file__).resolve().parent
PRE=D.parents[1];L=PRE.parent/'local/round065/hand'
sys.path.insert(0,str(PRE/'round064/move'))
import capture64,draw64
from capture64 import pan,spec,earlier
from describe64 import cells
from motion.audit import delta,coverage
keys=('ordinary','fresh','new','long','draw1','draw2','draw3','draw4')
def jobs(k):
    assert k in keys
    yield from (draw64 if k.startswith('draw')else capture64).jobs(k)
def path(v,k):return L/(spec(v)['source']+'-'+k+'.json.gz')
def header(v,k):
    return dict(method=pan.sha(Path(__file__).read_bytes()),inputs=pan.fp(list(jobs(k))),
                engine=pan.sha(Path(pan.__file__).read_bytes()),archive=spec(v)['after_sha256'])
def get(v,k):
    if v=='064' and k!='draw4':
        return (draw64 if k.startswith('draw')else capture64).get(v,k)
    data=json.loads(gzip.decompress(path(v,k).read_bytes()))
    assert data['stamp']==header(v,k)
    return data['rows']
def collect(v,k):
    assert __debug__ and sys.dont_write_bytecode
    assert v=='065'or v=='064' and k=='draw4'
    earlier.init(v)
    import reader
    assert reader.chains==getattr(reader,'round'+v)
    data=[];stat=Counter()
    for i,arm,cfg in jobs(k):
        r=pan.capture(cfg)
        r.update(i=i,arm=arm)
        stat['calls']+=1
        if 'error'in r:
            stat['refused']+=1
            print(i,arm,str(r)[:180],flush=True)
        if 'roll' in r.get('trace',{}):
            stat['roll']+=1
            for row in r['lines']:
                f=row.get('flow54')
                if f and f.get('entry65'):
                    stat['entry']+=1
                    want=f['entry65']['want']
                    got=1+sum(t==f['times'][0]for t,m in f['extra62'])
                    stat['want'+str(want)]+=1
                    stat['got'+str(got)]+=1
                    if got==3:print('block',i,arm,flush=True)
        elif k!='long' and not r.get('issues'):
            r={key:value for key,value in r.items()if key not in ('slots','lines','rows','tempo','motions')}
        if r.get('issues'):stat['warning']+=1
        data.append(r)
        if len(data)%60==0:print(k,i,arm,stat,flush=True)
    earlier.write(path(v,k),dict(stamp=header(v,k),rows=data))
    print('done',v,k,stat,flush=True)
if __name__=='__main__':collect(*sys.argv[1:])
