"""Private diagnostic built in a separate temporary directory from the sealed player."""
from pathlib import Path
from hashlib import sha256
import os,json,sys,shutil,tempfile,zipfile
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE.parent))
from round025.build import edit,hashes
PIN='782938bdeb41d9b4dfa7d118158bf5b725aef2a4eae5547788a2d6f9babbe669'
PARENT=ROOT/'local/round038/player-16c2763d2d43.zip'

def stage(player):
    if sha256(PARENT.read_bytes()).hexdigest()!=PIN:raise ValueError('Unrecognized R038')
    with zipfile.ZipFile(PARENT) as z:
        files=json.loads(z.read('r038/manifest.json'))['files']
        z.extractall(player,sorted(files))
    if hashes(player)!=files:raise ValueError('Parent failed verification')
    folder=player/'r039'
    folder.mkdir()
    shutil.copyfile(HERE/'hold39.py',folder/'hold39.py')
    ground=player/'r028/ground28.py'
    edit(ground,'def prove(base,trial,start,omit):','def prove(base,trial,start,omit,*,extension=None):')
    edit(ground,'    if prior(base)!=prior(trial):',"""    if extension is not None:
        from r039 import hold39
        if hold39.extension(base,trial,start,extension['approach'])!=extension:
            raise ValueError('Invalid extension')
    elif prior(base)!=prior(trial):""")
    edit(ground,'    if commitments(base,start)!=commitments(trial,start):',"""    if extension is not None:
        hold39.locked(base,trial,start,extension)
        from r029 import join29
        required=written(trial,{})
        join29.complete(trial,required,witness['assignments'])
    elif commitments(base,start)!=commitments(trial,start):""")
    edit(ground,'    return prepare36.rescue(base,offers,cut,prove,accept)',"""    planned=prepare36.rescue(base,offers,cut,prove,accept)
    if planned is not base or cut is None:
        return planned
    from r039 import hold39
    return hold39.rescue(base,offers,start,first['slot'],prove,accept)""")

def run(player):
    os.chdir(player)
    sys.path.insert(0,str(player))
    import reader,keyaudit,substitution15
    from r029 import join29
    from r039 import hold39
    from unittest.mock import patch
    panel=json.loads((HERE.parent/'round038/transfer/panel.json').read_bytes())
    prior=json.loads((ROOT/'local/round038/transfer/observations.json').read_bytes())['results']
    out={}
    original=hold39.require
    def why(ok,msg):
        if not ok:attempts.append(msg)
        original(ok,msg)
    for j,b in enumerate(prior):
        if b['clean']:continue
        attempts=[]
        cfg=panel[j]['cfg']
        with patch.object(hold39,'require',why):
            p=reader.chains(**cfg)
        raw=reader.verified38(p)
        trace=p['round024']
        tag=trace['ground28'].get('continued39')
        if tag:
            decoded=keyaudit.decode(raw)
            assert keyaudit.scan(*decoded)['passed'] and substitution15.verify(*decoded,p['fingering']['assignments'])
            join29.complete(p,join29.sevenths(p,None),p['fingering']['assignments'])
        assert bool(tag)==(trace['sha256']!=b['midi'])
        out[j]=dict(old=b['midi'],midi=trace['sha256'],continued=tag,refusals=attempts)
        print(j,tag or attempts,flush=True)
    return out

def main():
    root=ROOT/'local/round039'
    root.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=root) as td:
        p=Path(td)/'reader'
        stage(p)
        h=hashes(p)
        out=run(p)
        os.chdir(ROOT)
    report=dict(base=PIN,trial=sha256(json.dumps(h,sort_keys=True).encode()).hexdigest(),results=out)
    (HERE/'pilot.json').write_text(json.dumps(report,indent=1)+'\n')
if __name__=='__main__':main()
