"""Build R145 from the pinned R144 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round144/player-6de438f59b1d.zip'
PIN='8c69030098a5ec0792b0110ff65ac0990f454fd39eb56d7b7abb24f63999cb7e'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r144/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r145').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R144','ContinuoNet R145'),('def round144(','def round145('),
        (' = round144\n',' = round144 = round145\n'),
        ('verified23 = verified144 =','verified23 = verified145 = verified144 ='),("model='R144'","model='R145'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R144'","trace['model']!='R145'")
    edit(st,'untreated R144 reference','untreated R145 reference')
    edit(p/'cadence11.py',"""                stop=round(t+d*gate)
                if m==env.sl[i+1].b""","""                stop=round(t+d*gate)
                # Honor the metrical shape, but bound the extra breath on the
                # moving pair in a long 7/6/3. No change to overlaps or ties.
                goal145,common=getattr(env,'retained143',(None,None))
                if goal145 is not None and i in (goal145-1,goal145) and m!=common and duration>=1.7:
                    limit=kb.ticks(.175 if i==goal145-1 else .230)
                    stop=max(stop,min(u,end-limit))
                if m==env.sl[i+1].b""")
    doc=p/'README.md'
    doc.write_text("# R145 · Limit the second release decision before the hand moves.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'145')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r145/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
