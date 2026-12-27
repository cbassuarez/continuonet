"""Build R150 from the pinned R149 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round149/player-8106614399f3.zip'
PIN='f18792b80707b8c0bffcc3cf9a0e57ac20fc93b8c7c7b31ea0e59b63bc71b2de'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r149/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r150').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R149','ContinuoNet R150'),('def round149(','def round150('),
        (' = round149\n',' = round149 = round150\n'),
        ('verified23 = verified149 =','verified23 = verified150 = verified149 ='),("model='R149'","model='R150'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R149'","trace['model']!='R150'")
    edit(st,'untreated R149 reference','untreated R150 reference')
    speak=p/'r122/speak122.py'
    edit(speak,'            if grips04.feasible(p,i,trial):',"""            if landing141.landing(p,i)and getattr(p.env,'retained143',None):
                # R028 restores the committed bass on this branch. Compare
                # against that same bass in the exact local fingering proof.
                from r028 import ground28
                trial=ground28.preserve_left(trial,i)
            if grips04.feasible(p,i,trial):""")
    doc=p/'README.md'
    doc.write_text("# R150 · Use the previously promised lower hand in the seventh rehearsal.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'150')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r150/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
