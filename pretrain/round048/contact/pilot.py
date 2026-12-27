"""Check ordinary vs explicit off and two gestures on exposed jobs."""
from pathlib import Path
import os,sys,hashlib,pickle,gzip,json
for key in ('OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[key]='1'
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
LOCAL=ROOT/'local/round048/contact'
PLAYER=ROOT/'local/round047/player-03ffe500868c'
PRE=ROOT/'pretrain'
ARCHIVE='53ebd8ff0e2aafb848766c80aea5bb39f00d28154140f20982894d83f0e4e8f7'
ROUND=os.environ.get('STROKE_ROUND','047')
assert ROUND in ('047','048')
if ROUND=='048':
    PLAYER=ROOT/'local/round048/player-0a2d2d20a6ae'
    ARCHIVE='051ab49748de66a527aaf1162e97aa9a14fb66d9aa38f7c69987c2abb67bf35c'
    LOCAL=LOCAL/PLAYER.name
def sha(raw):return hashlib.sha256(raw).hexdigest()
def install():
    assert __debug__ and sys.dont_write_bytecode
    assert sha(PLAYER.with_suffix('.zip').read_bytes())==ARCHIVE
    doc=json.loads((PLAYER/f'r{ROUND}/manifest.json').read_bytes())
    assert sha(json.dumps(doc['files'],sort_keys=True).encode())==doc['sha256']
    assert PLAYER.name=='player-'+doc['sha256'][:12]
    for name,pin in doc['files'].items():assert sha((PLAYER/name).read_bytes())==pin
    os.chdir(PLAYER)
    sys.path[:0]=[str(PLAYER),str(PRE)]
    import reader
    assert Path(reader.__file__).parent==PLAYER
    LOCAL.mkdir(exist_ok=True,parents=True)
def original(k):
    path=ROOT/'local/round047/contact'/(k+'.pkl.gz')
    raw=path.read_bytes()
    assert sha(raw)==path.with_suffix('.sha').read_text()
    return pickle.loads(gzip.decompress(raw))['cfg']
def pilot():
    install()
    import reader
    from r024.strokes import strokes24
    for k in ('round028-72','round038-34','round039-57'):
        cfg=original(k)
        p=reader.chains(**cfg)
        digest=sha(reader.verified47(p))
        for mode in ('off','passing','held_up'):
            for label,fn in [('direct',lambda:strokes24.apply(p,mode)),('explicit',lambda:reader.chains(**cfg,stroke={'mode':mode}))]:
                try:
                    q=fn()
                    log=q['strokes24']
                    print(k,mode,label,log['status'],log['reference']==digest,log.get('change',{}).get('event'),flush=True)
                except Exception as exc:print(k,mode,label,type(exc).__name__,str(exc)[:120],flush=True)
if __name__=='__main__':pilot()
