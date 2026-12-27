"""Build R086 from the pinned R085 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round085/player-05eba2e96bb2.zip'
PIN='f406b4d956f66ed8da4c83e2c7a47fa63ecfddd68ea2533033115eb8d17adc9f'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r085/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r086').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R085','ContinuoNet R086'),('def round085(','def round086('),
        (' = round085\n',' = round085 = round086\n'),
        ('verified23 = verified85 =','verified23 = verified86 = verified85 ='),("model='R085'","model='R086'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R085'","trace['model']!='R086'")
    edit(st,'untreated R085 reference','untreated R086 reference')
    (p/'r086/return86.py').write_bytes((D/'return86.py').read_bytes())
    edit(p/'voice11.py',"""                    key=kb.keys[p]
                    if kb.abs(start)<max(key['off']+50*MS,key['onset']+147*MS):return events""",
         """                    from r086 import return86
                    key=kb.keys[p]
                    release=return86.release(kb,active,m,p,seq)
                    if kb.abs(start)<max(release+50*MS,key['onset']+147*MS):return events""")
    edit(p/'voice11.py',"""        if m in active:
            active[m].update(u=seq[0][1],off=kb.abs(seq[0][1]))""",
         """        if m in active:
            if any(k==m for _,_,k,*_ in seq[1:]):
                info['continuation86']=dict(pitch=m,onset=active[m]['a'],was=active[m]['u'],
                    lift=seq[0][1],returns=[l for l,_,k,*_ in seq[1:]if k==m])
            active[m].update(u=seq[0][1],off=kb.abs(seq[0][1]))""")
    doc=p/'README.md'
    doc.write_text("# R086 · Use the projected lift when a held key returns in an ornament.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'086')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r086/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
