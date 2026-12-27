"""R044 engineering regression. Read the 96 frozen jobs, write only under R044."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
OLD=HERE.parents[1]/'round043/transfer'
DATA=HERE.parents[2]/'local/round044/transfer'
sys.path.insert(0,str(OLD))
from capture import FROZEN,sha,check,panel,init,once,encode

PINS={
 'capture.py':'20551ad22cd0777e14ea56b7fc8b01dec99c329069af3dc7c233b295cfd08c1a',
 'audit.py':'0e81f7d6dfb70952c800cb253d69f1fce0254b9c34f25f3097a6de51dacc8f99',
 'compare.py':'7cce5da2f2970379f3c7810dc9c4e83402b87f154e5c0309795f1813ab42f800',
 'collateral.py':'7367928a914b6a9bc2ec3ff4733eb5e06c07e8fe9bd068b2b9711765a975ecf2'}
for k,v in PINS.items():check(OLD/k,v)


def replay(player,pin):
    assert player.parent.name=='round044'
    check(player.with_suffix('.zip'),pin)
    data=panel()
    assert len(data)==96 and sum(job['cfg']['passes'] for i,job,design in data)==240
    results=[]
    with ProcessPoolExecutor(max_workers=2,initializer=init,initargs=(player,)) as pool:
        for i,r in enumerate(pool.map(once,data)):
            assert r['index']==i
            results.append(r)
            if 'error' in r and sum('error' in s for s in results)<=2:print(i,r['error'],flush=True)
            if (i+1)%16==0:print(i+1,'jobs, errors',sum('error' in s for s in results),flush=True)
    record=encode(dict(frozen=FROZEN,archive=pin,method=PINS['capture.py'],
                       driver=sha(Path(__file__).read_bytes()),results=results))
    out=DATA/(player.name+'.json')
    DATA.mkdir(exist_ok=True,parents=True)
    if out.exists():assert out.read_bytes()==record
    else:out.write_bytes(record)
    print('Capture',sha(record))
    assert not any('error' in r for r in results)


if __name__=='__main__':replay(Path(sys.argv[1]).resolve(),sys.argv[2])
