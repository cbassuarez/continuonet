"""Build an isolated, unsealed R029 control with only the projection patch."""
from hashlib import sha256
from pathlib import Path
from tempfile import mkdtemp
import json,sys,shutil

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path[:0]=[str(HERE),str(ROOT/'pretrain')]
from module import apply
from round023.build import hashes,edit

def stage():
    source=ROOT/'local/round029/player-1d47a3183c3d'
    files=json.loads((source/'r029/manifest.json').read_bytes())['files']
    assert sha256(json.dumps(files,sort_keys=True).encode()).hexdigest()=='1d47a3183c3dd310148ffc29ceb876b5ed5300ea719d4fd5da3243883a806395'
    target=ROOT/'local/round030/edits'
    target.mkdir(parents=True,exist_ok=True)
    copy=Path(mkdtemp(dir=target,prefix='stage-'))
    for name in files:
        (copy/name).parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(source/name,copy/name)
    assert hashes(copy)==files
    apply(copy,edit)
    updated=hashes(copy)
    assert set(updated)==set(files)
    assert [k for k in files if files[k]!=updated[k]]==['r029/join29.py']
    compile((copy/'r029/join29.py').read_bytes(),'join29.py','exec')
    info=dict(status='isolated R029 projection test',files=updated,sha256=sha256(json.dumps(updated,sort_keys=True).encode()).hexdigest())
    (copy/'r030').mkdir()
    (copy/'r030/manifest.json').write_text(json.dumps(info))
    return copy

if __name__=='__main__':
    print(stage())
