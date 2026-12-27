"""Replay identical requests against R034. Keep the original held verdict."""
from pathlib import Path
from hashlib import sha256
from concurrent.futures import ProcessPoolExecutor
import json,sys
HERE=Path(__file__).resolve().parent
REC=HERE.parent/'round033/recognize'
sys.path.insert(0,str(REC))
import run

def replay(player):
    info=run.pins(player,True)
    baseline=json.loads((REC/'646faf48671a-dance.json').read_bytes())
    for key in ('plan','panel','replay','dance'):
        assert info[key]==baseline['pins'][key]
    raw=(run.OUT/'646faf48671a-dance.jsonl').read_bytes()
    assert sha256(raw).hexdigest()==baseline['pins']['observations']
    header,*rows=map(json.loads,raw.splitlines())
    jobs=run.jobs(True)
    changed=[]
    count=0
    with ProcessPoolExecutor(max_workers=2,initializer=run.init,initargs=(player,)) as pool:
        for i,(r,q) in enumerate(zip(rows,pool.map(run.replay,jobs),strict=True)):
            if i%24==0:print(i,flush=True)
            assert r['input']==q['input'] and r['line']==q['line'] and r['clock']==q['clock']
            for key in ('rows','checks'):
                for name,value in r[key].items():
                    count+=1
                    if run.encode(q[key][name])!=run.encode(value):
                        changed.append(dict(index=i,field=key,style=name,was=value.get('midi'),
                            now=q[key][name].get('midi'),reason=q[key][name].get('declined')))
            count+=bool(q['checks']) # first-arm repeat is independently checked by run.replay
    result=dict(baseline=baseline['pins'],current=info,attempted=count,changed=changed)
    (HERE/'dance.json').write_text(json.dumps(result,indent=1)+'\n')
    print(count,len(changed))
    assert count==720 and not changed
if __name__=='__main__':replay(Path(sys.argv[1]).resolve())
