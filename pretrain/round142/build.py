"""Build R142 from the pinned R141 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round141/player-dfc91741f5bc.zip'
PIN='c579bfdc5ff8f7222c7cd77a1d08456ef01974f54d528d7bf54c72783dc33d87'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r141/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r142').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R141','ContinuoNet R142'),('def round141(','def round142('),
        (' = round141\n',' = round141 = round142\n'),
        ('verified23 = verified141 =','verified23 = verified142 = verified141 ='),("model='R141'","model='R142'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R141'","trace['model']!='R142'")
    edit(st,'untreated R141 reference','untreated R142 reference')
    (p/'r142/sixth142.py').write_bytes((D/'sixth142.py').read_bytes())
    gate=p/'r141/landing141.py'
    edit(gate,"from r123 import change123","from r123 import change123\nfrom r142 import sixth142")
    edit(gate,"getattr(s,'arrival',None)not in ('half','evaded')","getattr(s,'arrival',None)not in ('half','evaded','phrygian')")
    edit(gate,'        if flow:',"""        if s.arrival=='phrygian' and not sixth142.stepped(p,i):continue
        if flow:""")
    edit(p/'r122/speak122.py',"        getattr(s,'arrival',None)=='phrygian' or e.carry[i] or s.d<=0):",
         "        (getattr(s,'arrival',None)=='phrygian'and not landing141.landing(p,i)) or e.carry[i] or s.d<=0):")
    doc=p/'README.md'
    doc.write_text("# R142 · Keep the upper step down over a long Phrygian half cadence.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'142')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r142/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
