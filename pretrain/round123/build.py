"""Build R123 from the pinned R122 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round122/player-9163549ecb14.zip'
PIN='cf15250bcde97bff425a81f18d4291300b568d201641be3beea49a3116139c6f'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r122/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r123').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R122','ContinuoNet R123'),('def round122(','def round123('),
        (' = round122\n',' = round122 = round123\n'),
        ('verified23 = verified122 =','verified23 = verified123 = verified122 ='),("model='R122'","model='R123'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R122'","trace['model']!='R123'")
    edit(st,'untreated R122 reference','untreated R123 reference')
    (p/'r123/change123.py').write_bytes((D/'change123.py').read_bytes())
    a=p/'r122/speak122.py'
    edit(a,'from r117 import renew117','from r117 import renew117\nfrom r123 import change123')
    edit(a,'state=dict(level=float(amount),fixed=frozenset())',
        "state=dict(level=float(amount),fixed=frozenset(),keep=(kw.get('continuation')or{}).get('keep'))")
    edit(a,"    pedal=any(0<=j<len(e.sl)and e.sl[j].b==s.b and e.sl[j].cycle==s.cycle for j in (i-1,i+1))",
         """    keep=state['keep']
    if keep is not None and s.event>=keep:return
    pedal=change123.repeated(e,i,keep)""")
    edit(p/'voice15.py','                for j in (i-1,i,i-2,i-3):',"""                from r123 import change123
                for j in change123.retries(p,i,f):""")
    doc=p/'README.md'
    doc.write_text("# R123 · Free the hand on the grip where it runs out of fingers.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'123')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r123/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
