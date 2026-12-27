"""Unchanged native calls on a sealed fresh panel."""
from pathlib import Path
import json,sys
HERE=Path(__file__).resolve().parent
LOCAL=HERE.parents[2]/'local'
DATA=LOCAL/'round044/unseen'
from importlib.util import spec_from_file_location,module_from_spec
spec=spec_from_file_location('driver44',HERE.parent/'transfer/replay.py')
helper=module_from_spec(spec)
spec.loader.exec_module(helper)
PINS=helper.PINS
from capture import sha,check,ProcessPoolExecutor,init,once,encode
FROZEN='4eec5a8012b4fb178385b615b3fc3697209476f06854c97760761db11d7cfd8a'
ARCHIVES={
 'round042/player-9dbbd899f0ff':'4017f725191dc6b4c4c6f5b03cb23b09becde88aebfc262e3c32e0edeecf95d6',
 'round044/player-c54b40fc27ad':'15caaca97244f158b611135b8696e0b0d29934012b5eef3ea75dd7070da0b1b9'}


def jobs():
    assert __debug__ and sys.dont_write_bytecode
    spec=json.loads(check(HERE/'frozen.json',FROZEN))
    check(HERE/'PLAN.md',spec['plan'])
    check(HERE/'design.py',spec['method'])
    rows=json.loads(check(HERE/'panel.json',spec['panel']))
    assert len(rows)==32
    return [(i,j,spec['designs'][j['design']]) for i,j in enumerate(rows)]


def main():
    cases=jobs()
    DATA.mkdir(exist_ok=True,parents=True)
    for rel,pin in ARCHIVES.items():
        player=LOCAL/rel
        check(player.with_suffix('.zip'),pin)
        items=[]
        with ProcessPoolExecutor(max_workers=2,initializer=init,initargs=(player,)) as pool:
            for i,result in enumerate(pool.map(once,cases)):
                assert result['index']==i
                items.append(result)
                if result.get('error'):print(result['error'],flush=True)
                if (i+1)%8==0:print(player.name,i+1,flush=True)
        raw=encode(dict(driver=sha(Path(__file__).read_bytes()),method=PINS['capture.py'],
                        archive=pin,frozen=FROZEN,results=items))
        out=DATA/(player.name+'.json')
        if out.exists():assert out.read_bytes()==raw
        else:out.write_bytes(raw)
        print(sha(raw),flush=True)


if __name__=='__main__':main()
