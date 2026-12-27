"""Seal the internal player with portable clock observations and complete credits."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile,shutil
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE.parent))
from round025.build import edit,hashes,seal
sys.path.insert(0,str(HERE))
from inside import install
PIN='30d56747d529dde914e8a90ba550fec72773cc39eaee5a1e542b2aeefaffe119'
PARENT=ROOT/'local/round054/player-0be3c97ec64a.zip'
WORK=ROOT/'local/round055'

def stage(player):
    if sha256(PARENT.read_bytes()).hexdigest()!=PIN:raise ValueError('Unrecognized R054')
    with zipfile.ZipFile(PARENT) as z:
        files=json.loads(z.read('r054/manifest.json'))['files']
        z.extractall(player,sorted(files))
    if hashes(player)!=files:raise ValueError('Parent failed verification')
    reader=player/'reader.py'
    edit(reader,'ContinuoNet R054','ContinuoNet R055')
    edit(reader,'def round054(','def round055(')
    edit(reader,'round053 = round054','round053 = round054 = round055')
    edit(reader,'verified54 = verified53','verified55 = verified54 = verified53')
    edit(reader,"model='R054'","model='R055'")
    stroke=player/'r024/strokes/strokes24.py'
    edit(stroke,"trace['model']!='R054'","trace['model']!='R055'")
    edit(stroke,'untreated R054 reference','untreated R055 reference')
    install.apply(player,edit)
    shutil.copyfile(HERE/'guard55.py',player/'r055/guard55.py')
    edit(player/'r054/perform54.py','    return marks',
         '    from r055 import guard55\n    guard55.preserve(base,p,flow,marks,keep)\n    return marks')
    intro=player/'README.md'
    intro.write_bytes((HERE/'PLAYER.md').read_bytes()+intro.read_bytes())

def build():
    path=seal(stage,WORK,PIN,'055')
    import io,copy
    archive=path.with_suffix('.zip')
    compressed=io.BytesIO()
    original=archive.read_bytes()
    with zipfile.ZipFile(io.BytesIO(original)) as src,zipfile.ZipFile(compressed,'w') as dst:
        for item in src.infolist():
            dst.writestr(copy.copy(item),src.read(item),compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    with zipfile.ZipFile(io.BytesIO(original)) as before,zipfile.ZipFile(compressed) as after:
        assert before.namelist()==after.namelist()
        assert all(before.read(f)==after.read(f) for f in before.namelist())
    packed=compressed.getvalue()
    result=dict(before=len(original),before_sha256=sha256(original).hexdigest(),after=len(packed),
                after_sha256=sha256(packed).hexdigest(),parent=len(PARENT.read_bytes()),files=len(hashes(path)))
    (HERE/'compression.json').write_text(json.dumps(result,indent=1)+'\n')
    tmp=archive.with_suffix('.packing')
    tmp.write_bytes(packed)
    tmp.replace(archive)
    return path

if __name__=='__main__':print(build())
