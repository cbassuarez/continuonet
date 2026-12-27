"""Build R092 from the pinned R089 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round089/player-b4283d6045db.zip'
PIN='63e6ac66255e2861f29f42db0af1da5812b9e7b4e9f2a139fd2aee16ed1e749f'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r089/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r092').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R089','ContinuoNet R092'),('def round089(','def round092('),
        (' = round089\n',' = round089 = round092\n'),
        ('verified23 = verified89 =','verified23 = verified92 = verified89 ='),("model='R089'","model='R092'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R089'","trace['model']!='R092'")
    edit(st,'untreated R089 reference','untreated R092 reference')
    root=p/'r092'
    (root/'room92.py').write_bytes((D/'room92.py').read_bytes())
    spec=json.loads((D/'choice.json').read_bytes())
    assert spec['selected']=='mean'
    assert spec['script']==sha256((D/'fit92.py').read_bytes()).hexdigest()
    assert spec['plan']==sha256((D/'FIT.md').read_bytes()).hexdigest()
    assert spec['inputs']==sha256((D/'contacts.json').read_bytes()).hexdigest()
    (root/'bite92.json').write_text(json.dumps(dict(log_ms=spec['betas']['mean'][0]),indent=1)+'\n')
    edit(p/'voice14.py',"""        result=list(events)
        if branch['handoff']:""","""        if selected=='space':
            from r092 import room92
            branch=room92.place(self,i,events,branch)
        result=list(events)
        if branch['handoff']:""")
    doc=p/'README.md'
    doc.write_text("# R092 · Give a short neighbor room inside an opening chord.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'092')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r092/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
