"""A single-process native run on the frozen challenge."""
from pathlib import Path
import json,sys
HERE=Path(__file__).resolve().parent
PREV=HERE.parent/'transfer'
DATA=HERE.parents[2]/'local/round046/challenge'
sys.path.insert(0,str(PREV))
from read46 import sha,check,LOCAL,ARCHIVES,init,once,encode
FROZEN='f03ccb40c0b849e50fea3fbf2ab52e78860ea232484ab6a6899edf667d42c9b0'


def jobs():
    assert __debug__ and sys.dont_write_bytecode
    spec=json.loads(check(HERE/'frozen.json',FROZEN))
    check(HERE/'PLAN.md',spec['plan'])
    check(HERE/'design.py',spec['method'])
    panel=json.loads(check(HERE/'panel.json',spec['panel']))
    assert len(panel)==32
    return [(i,x,spec['designs'][x['design']]) for i,x in enumerate(panel)]


def main():
    name=sys.argv[1]
    assert name in ARCHIVES
    player=LOCAL/name
    check(player.with_suffix('.zip'),ARCHIVES[name])
    init(player)
    rows=[]
    for job in jobs():
        r=once(job)
        if r.get('error'):print(r['error'],flush=True)
        rows.append(r)
        if len(rows)%8==0:print(player.name,len(rows),flush=True)
    raw=encode(dict(driver=sha(Path(__file__).read_bytes()),reader=sha((PREV/'read46.py').read_bytes()),
                    frozen=FROZEN,archive=ARCHIVES[name],results=rows))
    DATA.mkdir(exist_ok=True,parents=True)
    out=DATA/(player.name+'.json')
    if out.exists():assert raw==out.read_bytes()
    else:out.write_bytes(raw)
    print(sha(raw),flush=True)


if __name__=='__main__':main()
