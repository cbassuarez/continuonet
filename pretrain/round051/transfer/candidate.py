"""Use the unchanged replay plus a detached check of the new optional boundary field."""
from pathlib import Path
from unittest.mock import patch
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import read51 as baseline
from read51 import HERE,OUT,LOCAL,LOCK,check,init,sha,encode,ProcessPoolExecutor,jobs


def candidate(pair):
    from r024.ledger24 import fingerprint
    original=baseline.read
    def capture(*args):
        arm,after=original(*args)
        if after is not None:
            old=dict(after['body'])
            proof=old.pop('ground51',None)
            assert after['digest']==fingerprint(after['body'])
            arm.update(only_proof_removed=fingerprint(old),proof=proof)
        return arm,after
    with patch.object(baseline,'read',capture):
        return baseline.attempt(pair)


def main():
    player=LOCAL/sys.argv[1]
    pin=sys.argv[2]
    check(player.with_suffix('.zip'),pin)
    assert player.parent.name=='round051'
    rows=[]
    with ProcessPoolExecutor(max_workers=2,initializer=init,initargs=(player,)) as pool:
        for i,row in enumerate(pool.map(candidate,enumerate(jobs()))):
            if 'error' in row and not any('error' in x for x in rows):print(i,row['error'][-600:],flush=True)
            rows.append(row)
            if row['stages']:
                log=row['stages'][-1].get('memory',{}).get('memory42',{})
                if log.get('attempts'):print(i,log.get('status'),log.get('event'),log['attempts'],flush=True)
            if (i+1)%12==0:print('done',i+1,flush=True)
    blob=encode(dict(archive=pin,plan=LOCK,method=sha((HERE/'read51.py').read_bytes()),
              extra=sha(Path(__file__).read_bytes()),rows=rows))
    path=OUT/(player.name+'.json')
    if path.exists():assert path.read_bytes()==blob
    else:path.write_bytes(blob)
    print(sha(blob))


if __name__=='__main__':main()
