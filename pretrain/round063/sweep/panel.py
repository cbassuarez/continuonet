"""Paired native-reader capture from intact archives. No algorithm switches in a call."""
from pathlib import Path
from collections import Counter
from hashlib import sha256
import gzip,json,sys
D=Path(__file__).resolve().parent
PRE=D.parents[1];L=PRE.parent/'local/round063/sweep'
sys.path.insert(0,str(PRE/'round062'))
from motion import run as earlier
pan=earlier.pan
def jobs(panel):
    if panel in ('long','ordinary'):
        yield from earlier.jobs(panel)
        return
    if panel=='fresh':
        for i,arm,cfg in pan.jobs():
            if arm=='ordinary':
                for seed in range(633050,633066):
                    yield i,str(seed),dict(cfg,seed=seed)
        return
    raise ValueError(panel)
def spec(version):
    return json.loads((PRE/('round'+version)/'candidate.json').read_bytes())
def path(version,panel):
    return L/(spec(version)['source']+'-'+panel+'.json.gz')
def stamp(version,panel):
    return dict(archive=spec(version)['after_sha256'],panel=panel,inputs=pan.fp(list(jobs(panel))),
        method=pan.sha(Path(__file__).read_bytes()),base=pan.sha(Path(pan.__file__).read_bytes()))
def recover(version,panel):
    if version=='062' and panel in ('long','ordinary'):return earlier.recover(version,panel)
    table=json.loads(gzip.decompress(path(version,panel).read_bytes()))
    assert table['stamp']==stamp(version,panel)
    return table['rows']
def capture(version,panel):
    assert not (version=='062' and panel!='fresh')
    earlier.init(version)
    import reader
    assert reader.chains is getattr(reader,'round'+version)
    rows=[];summary=Counter()
    for k,(i,arm,cfg)in enumerate(jobs(panel)):
        r=pan.capture(cfg)
        r.update(i=i,arm=arm)
        if 'error'in r:summary['error']+=1
        tr=r.get('trace',{})
        if 'roll'in tr:
            summary['roll']+=1
            summary['partners']+=tr['roll'].get('joined',0)
            summary['bridges']+=int(bool(tr['roll']['bridge']))
        elif panel!='long' and not r.get('issues'):
            r={k:v for k,v in r.items()if k in ('i','arm','trace','raw','issues','prior','support','real','bass','registration','error','reason')}
        if r.get('issues'):summary['issues']+=1
        if 'ending'in tr:summary['ending']+=1
        rows.append(r)
        if k%40==0:print(k,summary,flush=True)
    earlier.write(path(version,panel),dict(stamp=stamp(version,panel),rows=rows))
    print(version,panel,len(rows),summary)
if __name__=='__main__':capture(*sys.argv[1:])
