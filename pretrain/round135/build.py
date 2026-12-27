"""Build R135 from the pinned R134 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round134/player-7297429632ba.zip'
PIN='dba7e71b98a55e4b23fc388de5accb24cb3264fc12430c9a8d0a3bafef54eb79'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r134/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r135').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R134','ContinuoNet R135'),('def round134(','def round135('),
        (' = round134\n',' = round134 = round135\n'),
        ('verified23 = verified134 =','verified23 = verified135 = verified134 ='),("model='R134'","model='R135'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R134'","trace['model']!='R135'")
    edit(st,'untreated R134 reference','untreated R135 reference')
    (p/'r135/debt135.py').write_bytes((D/'debt135.py').read_bytes())
    bridge=p/'r029/join29.py'
    edit(bridge,'from r129 import entrance129','from r129 import entrance129\nfrom r135 import debt135')
    edit(bridge,'            if resolve:entrance129.through(p,state,protect,layout)',
         """            if resolve==4:debt135.connect(p,state,protect,layout)
            elif resolve:entrance129.through(p,state,protect,layout)""")
    edit(bridge,'                paths=entrance129.trials(','                paths=debt135.trials(')
    edit(bridge,"                    if early:result['early134']=early",
         """                    if early:result['early134']=early
                    if resolve==4:result['debt135']=debt135.confirm(value,state,result)""")
    doc=p/'README.md'
    doc.write_text("# R135 · Carry the promised entrance through a change of register.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'135')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r135/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
