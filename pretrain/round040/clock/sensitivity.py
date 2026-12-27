"""Sealed R040 sensitivity. All patches are temporary and process-local."""
from pathlib import Path
from unittest.mock import patch
import gzip,inspect,json,os,sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
WORK=ROOT/'local/round040'
OUT=WORK/'clock'
PLAYER=WORK/'player-bde17aab1ec4'
sys.path.insert(0,str(HERE.parent/'transfer'))
import candidate as cand
from capture import checked,encode,digest,fp,init,jobs

REF='d0d38529750bad9853a3b27e178c2aee9e8049e278fbfcb8e86a80f993bf3e0f'
ARCHIVE='3eac4387a24716b788807428c470fc25ec4f57c167b626b1d2fac4d9383d8940'
MODULE='6a49ea21e5464f5c35724229416985dc3d4eb944b0b336c00c3b12eda70913a9'


def enter():
    assert __debug__ and sys.dont_write_bytecode
    checked(PLAYER.with_suffix('.zip'),ARCHIVE)
    checked(PLAYER/'r040/manifest.json','acdcbfc248503aa956c18ce7fbcffa080d052869148a33492b802dfdcd2585d7')
    checked(PLAYER/'r040/return40.py',MODULE)
    init('round040/'+PLAYER.name)
    OUT.mkdir(exist_ok=True,parents=True)


def strict():
    from r040 import return40 as r
    assert r.UNIT==960000
    body=inspect.getsource(r.motif)
    old='return round(n*UNIT/g.scale)'
    assert body.count(old)==1
    new='assert n in (100,150) and int(g.scale)==g.scale and g.scale>0\n        return (n*UNIT+int(g.scale)-1)//int(g.scale)'
    env=vars(r).copy()
    exec(compile(body.replace(old,new),'<clock40 integer ceil>','exec'),env)
    return env['motif']


def transfer():
    obj=json.loads(checked(WORK/'transfer'/f'{PLAYER.name}.json',REF))
    for name,key in [('capture.py','capture'),('candidate.py','run'),('panel.json','panel')]:
        checked(HERE.parent/'transfer'/name,obj['pins'][key])
    assert obj['pins']['candidate']==ARCHIVE
    return jobs()[0],obj['results']


def main():
    panel,previous=transfer()
    enter()
    from r040 import return40 as r
    original=r.motif
    method=strict()
    for i,(item,a) in enumerate(zip(panel,previous,strict=True)):
        with patch.object(r,'motif',method):
            b=cand.trial((i,item))
        assert r.motif is original and 'error' not in b,(i,b.get('error'))
        assert b['index']==a['index']==i and b['status']==a['status']=='played'
        assert b['clock']==a['clock'] and b['score']==a['score'] and b['ground']==a['ground']
        assert b['return_trace']['ordinary']==a['return_trace']['ordinary']
        (OUT/f'transfer-{i:03d}.json.gz').write_bytes(gzip.compress(encode(b),compresslevel=2,mtime=0))
        b=json.loads(encode(b))  # Compare the same list representation used in both stored files.
        if a!=b or i%16==15:
            print(i,'changed',[k for k in a if a[k]!=b[k]],flush=True)
    checked(PLAYER/'r040/return40.py',MODULE)


if __name__=='__main__':
    main()
