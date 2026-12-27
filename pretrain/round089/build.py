"""Build R089 from the pinned R088 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round088/player-7a9b84227b61.zip'
PIN='fbefe318d79e9776b183646716052389c6ce70794c6ca1a0aa6cb481126ff2a7'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r088/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r089').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R088','ContinuoNet R089'),('def round088(','def round089('),
        (' = round088\n',' = round088 = round089\n'),
        ('verified23 = verified88 =','verified23 = verified89 = verified88 ='),("model='R088'","model='R089'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R088'","trace['model']!='R089'")
    edit(st,'untreated R088 reference','untreated R089 reference')
    (p/'r089/priority89.py').write_bytes((D/'priority89.py').read_bytes())
    v=p/'voice11.py'
    edit(v,"        seq=[];ready={}\n        for j in range(n-int(bind)):", """        seq=[];ready={};freed86=False
        for j in range(n-int(bind)):""")
    edit(v,"                    if kb.abs(start)<max(release+50*MS,key['onset']+147*MS):return events","""                    if kb.abs(start)<max(release+50*MS,key['onset']+147*MS):return events
                    if kb.abs(start)<key['off']+50*MS:
                        from r089 import priority89
                        if not priority89.ready(self,i):return events
                        freed86=True""")
    edit(v,"            if any(k==m for _,_,k,*_ in seq[1:]):","            if freed86:" )
    doc=p/'README.md'
    doc.write_text("# R089 · Resolve the bass and seventh before a held-key ornament.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'089')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r089/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
