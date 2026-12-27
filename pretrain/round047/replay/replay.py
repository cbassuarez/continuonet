"""Replay sealed R047 ordinary and requested outputs against frozen R046 plans."""
from pathlib import Path
from copy import deepcopy
from hashlib import sha256
import gzip,json,os,pickle,sys
for name in ('OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[name]='1'
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
PLAYER=ROOT/'local/round047/player-03ffe500868c'
ARCHIVE='53ebd8ff0e2aafb848766c80aea5bb39f00d28154140f20982894d83f0e4e8f7'
FROZEN='bcabf3b1a2cb7de6a8ddc108a293ae4e9deb3770c250f7bd5ef91b024343cafd'
OLD=ROOT/'local/round047/contact'
OUT=ROOT/'local/round047/replay'/PLAYER.name


def sha(raw):return sha256(raw).hexdigest()


def frozen():
    pins={str(p.relative_to(ROOT)):sha(p.read_bytes()) for target in (OLD,HERE.parent/'contact')
          for p in target.iterdir() if p.is_file()}
    assert sha(json.dumps(pins,sort_keys=True,separators=(',',':')).encode())==FROZEN


def install():
    assert __debug__ and sys.dont_write_bytecode
    frozen()
    assert sha(PLAYER.with_suffix('.zip').read_bytes())==ARCHIVE
    doc=json.loads((PLAYER/'r047/manifest.json').read_bytes())
    assert sha(json.dumps(doc['files'],sort_keys=True).encode())==doc['sha256']
    assert PLAYER.name=='player-'+doc['sha256'][:12]
    for name,pin in doc['files'].items():assert sha((PLAYER/name).read_bytes())==pin
    os.chdir(PLAYER)
    sys.path[:0]=[str(PLAYER),str(ROOT/'pretrain')]
    import reader
    assert Path(reader.__file__).parent==PLAYER
    OUT.mkdir(exist_ok=True,parents=True)


def load(path):
    raw=path.read_bytes()
    assert sha(raw)==path.with_suffix('.sha').read_text()
    return pickle.loads(gzip.decompress(raw))


def files():
    paths=sorted(OLD.glob('*.pkl.gz'))
    assert len(paths)==39
    return paths


def capture(idx,n):
    install()
    import reader
    for mode in ('whole','empty'):
        d=OUT/mode
        d.mkdir(exist_ok=True)
        for path in files()[idx::n]:
            job=load(path)
            packet={}
            k=path.name.split('.')[0]
            for event in (None,*job['sites']):
                opts=deepcopy(job['cfg'])
                if event is not None:opts['pince']=dict(event=event)
                if mode=='empty':opts['continuation']={}
                expected=job['ordinary'] if event is None else job['planned'][event]
                try:
                    q=reader.chains(**deepcopy(opts))
                    packet[event]=q
                    data=reader.verified47(q)
                    for key in ('fingering','actions','structure','voicelines'):
                        assert expected[key]==q[key],key
                    assert sha(data)==expected['round024']['sha256'],'MIDI'
                    assert expected['round024'].get('pince')==q['round024'].get('pince'),'status'
                except Exception as exc:
                    print('DIFFERENCE',mode,k,event,type(exc).__name__,str(exc)[:170],flush=True)
                    if event not in packet:packet[event]=dict(error=repr(exc))
            dest=d/path.name
            if dest.exists():assert packet==load(dest)
            else:
                blob=gzip.compress(pickle.dumps(packet,protocol=5),compresslevel=1,mtime=0)
                dest.write_bytes(blob)
                dest.with_suffix('.sha').write_text(sha(blob))
            print(mode,k,list(job['sites']),flush=True)
    frozen()


if __name__=='__main__':capture(*map(int,sys.argv[1:]))
