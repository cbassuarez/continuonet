"""Build R078 from the pinned R077 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round077/player-e6982c6d8602.zip'
PIN='6d4e92195e3cda33a6080acf3c7a89ca0dfbc793d2f56a2f2c6fa8148cd3d023'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r077/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r078').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R077','ContinuoNet R078'),('def round077(','def round078('),
        (' = round077\n',' = round077 = round078\n'),
        ('verified23 = verified77 =','verified23 = verified78 = verified77 ='),("model='R077'","model='R078'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R077'","trace['model']!='R078'")
    edit(st,'untreated R077 reference','untreated R078 reference')
    notation=p/'r073/notation73.py'
    edit(notation,'def expand(text,key):',"""def prediction(fig):
    # A third may be written as its sign alone. An accidental cancelling
    # the signature has already become an explicit natural in third().
    return fig+'3' if fig in ('#','b','n') else fig

def expand(text,key):""")
    edit(p/'choice20.py','def descriptor(p,b,d,before,after,strong,fig=""):',"""def descriptor(p,b,d,before,after,strong,fig=""):
    from r073.notation73 import prediction
    fig=prediction(fig)""")
    edit(p/'mr09.py',"    raised=major_dominant and slot.text=='#3'","""    from r073.notation73 import prediction
    raised=major_dominant and prediction(slot.text)=='#3'""")
    doc=p/'README.md'
    doc.write_text("# R078 · One predictor input for equivalent figures\n\nKeep the written figure and use its normalized sign for movement decisions.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'078')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r078/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
