"""Lock original prompts and transport source separately from both routes of measurement."""
from pathlib import Path
import sys,subprocess,json,hashlib,os
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
SITE=Path(os.environ.get('CONTINUONET_SITE',str(ROOT.parent/'cbassuarez.github.io/public/labs/continuonet')))
DEV=ROOT/'dev'
OUT=ROOT/'local/round050/behavior'
PRE=ROOT/'pretrain'
PLAYER=ROOT/'local/round049/player-cc01b511a8f3'
ARCHIVE='4c25f98e68dcea8541d39d945cd259208ad9d27f935394ccc6cc0ce3a63f098a'
def sha(b):return hashlib.sha256(b).hexdigest()
def filehash(f):return sha(f.read_bytes())
def lock(p,v):
    if p.exists():assert p.read_bytes()==v,p
    else:p.write_bytes(v)
def previous_server():
    # serve.py is inspected as historical source only. Neither version is imported.
    old='613e1672cd736cffbb75168e0964ebe0629501a2964de04dd43f350512c6e48a'
    source=(DEV/'serve.py').read_bytes()
    if sha(source)==old:return source
    snapshot=OUT/'serve-before.py'
    if snapshot.exists():
        prior=snapshot.read_bytes()
    else:
        # Permit a clean checkout after the exact version-gated R050 insertion.
        insertion=(HERE/'serve-insertion.txt').read_bytes()
        assert source.count(insertion)==1
        finish=(HERE/'finish-insertion.txt').read_bytes()
        prior=source.replace(insertion,b'',1).replace(finish,b'',1)
    assert sha(prior)==old
    return prior


def pins():
    return dict(plan=filehash(HERE/'PLAN.md'),panel=filehash(HERE/'panel.json'),wire=filehash(HERE/'wire.mjs'),
             dev={'sequence.py':filehash(DEV/'sequence.py'),'serve.py':sha(previous_server())},
             site={n:filehash(SITE/n) for n in ('script.js','character.js','music.js','figures.js','worker.js','bridge.py','players.js')},
             prior=filehash(PRE/'round033/recognize/panel.json'),features=filehash(PRE/'round033/recognize/score.py'),archive=ARCHIVE)


def main():
    assert __debug__ and sys.dont_write_bytecode and filehash(PLAYER.with_suffix('.zip'))==ARCHIVE
    sys.path.insert(0,str(PRE/'round040/transfer'))
    from freeze import shape
    panel=json.loads((HERE/'panel.json').read_bytes())
    past=json.loads((PRE/'round033/recognize/panel.json').read_bytes())
    old={shape(a['text']) for a in past['grounds']}
    new=[shape(a['text']) for a in panel]
    print(new,[i for i,v in enumerate(new) if v in old])
    assert len(set(new))==len(panel)==8 and not set(new)&old
    assert len(set(a['seed'] for a in panel))==8 and not set(a['seed'] for a in panel)&set(past['seeds'])
    wire=subprocess.check_output(['node',str(HERE/'wire.mjs'),str(SITE)])
    for pair in json.loads(wire):
        for cfg in pair['fixed']:
            assert all(cfg[k]==v for k,v in panel[pair['id']].items())
            assert cfg['bpm']==80 and cfg['passes']==2 and cfg['tries']==4
    assert len(json.loads(wire))==32
    assert 'reader' not in sys.modules
    lock(HERE/'wire.json',wire)
    payload=dict(pins=pins(),wire=sha(wire),shapes=new)
    lock(HERE/'lock.json',(json.dumps(payload,indent=1)+'\n').encode())
    print(filehash(HERE/'lock.json'))


if __name__=='__main__':main()
