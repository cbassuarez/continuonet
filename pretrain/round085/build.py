"""Build R085 from the pinned R084 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round084/player-54ea927e707f.zip'
PIN='caf333c0270893a7b385c494b0ff9ab01a689ba2d25f8c15ab65726a798afa46'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r084/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r085').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R084','ContinuoNet R085'),('def round084(','def round085('),
        (' = round084\n',' = round084 = round085\n'),
        ('verified23 = verified84 =','verified23 = verified85 = verified84 ='),("model='R084'","model='R085'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R084'","trace['model']!='R085'")
    edit(st,'untreated R084 reference','untreated R085 reference')
    (p/'r085/continue85.py').write_bytes((D/'continue85.py').read_bytes())
    edit(p/'r080/arrival80.py',"        state=intent83.prepare(keep82.remember(rehearsal(proposal,base,rank),base),base)","""        from r085 import continue85
        state=intent83.prepare(keep82.remember(rehearsal(proposal,base,rank),base),base)
        continue85.remember(state,base)""")
    edit(p/'r084/contour84.py',"    if not q or q['kind']in ('quiet','diminution'):return","    if not q or q['kind']in ('quiet','diminution','strand'):return")
    edit(p/'voice11.py',"""        if not self.decide(i,0,[0,z],[features(),features(play=1,space=space,accent=s.beat==0,
            before=cad,after=arriving,recent=recent,crowd=crowd/3)]) and preserve is None:return events""","""        from r085 import continue85
        take=self.decide(i,0,[0,z],[features(),features(play=1,space=space,accent=s.beat==0,
            before=cad,after=arriving,recent=recent,crowd=crowd/3)])
        if not continue85.gate(i,events,take,preserve,info):return events""")
    doc=p/'README.md'
    doc.write_text("# R085 · Keep the decision to move when a figure no longer fits.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'085')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r085/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
