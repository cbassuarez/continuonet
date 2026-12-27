"""Build R094 from the pinned R093 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round093/player-f725c7b485af.zip'
PIN='06349fa63c28dc855db0fdc3e6b4d0bc0ad9be71a933ea99706ff7dceec047bb'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r093/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r094').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R093','ContinuoNet R094'),('def round093(','def round094('),
        (' = round093\n',' = round093 = round094\n'),
        ('verified23 = verified93 =','verified23 = verified94 = verified93 ='),("model='R093'","model='R094'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R093'","trace['model']!='R094'")
    edit(st,'untreated R093 reference','untreated R094 reference')
    edit(p/'r093/spread93.py',"""    if (not chord or any(x[4]not in ('spread','place','division')or x[0]>=b for x in chord)""",
"""    def fixed(x):
        # An already resolved finger is left on its original key.
        return x[4]=='resolution' and x[0]==p.a and x[0]<a and x[1]>=c
    if (not chord or any((x[4]not in ('spread','place','division')and not fixed(x))
                    or x[0]>=b for x in chord)""")
    edit(p/'r093/spread93.py',"""    proposed=list(events)""","""    if any(fixed(x)and x[1]<=new['on'][-1]for x in chord):return bed,events
    proposed=list(events)""")
    doc=p/'README.md'
    doc.write_text("# R094 · Let a settled resolution remain down through the return of its neighbor.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'094')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r094/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
