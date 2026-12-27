"""Preserve spelling whenever the literal and keyboard readings already agree."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round073/player-d04ef7169fa9.zip'
PIN='3b620e07e48b70b23c0d0af9959890a21ac89b1a5c8605f179aa0df33e48b864'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r073/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r075').mkdir()
    reader=p/'reader.py'
    for a,b in [('ContinuoNet R073','ContinuoNet R075'),('def round073(','def round075('),
        ('round072 = round073','round072 = round073 = round075'),
        ('verified73 = verified72','verified75 = verified73 = verified72'),("model='R073'","model='R075'")]:
        edit(reader,a,b)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R073'","trace['model']!='R075'")
    edit(st,'untreated R073 reference','untreated R075 reference')
    edit(p/'r073/notation73.py',"""    if (fig=='#' and own<0) or (fig=='b' and own>0):fig='n'
    return fig+'3'""","""    if (fig=='#' and own<0) or (fig=='b' and own>0):return 'n3'
    return fig""")
    note=p/'README.md'
    note.write_text('# R075 · Retain the original figure when the pitches already agree\n\nPreserve an unambiguous lone sign. Only a cancellation needs an explicit natural third. All previous weights, sources and performance checks apply.\n\n'+note.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'075')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r075/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
