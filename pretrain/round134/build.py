"""Build R134 from the pinned R133 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round133/player-35caf2e4464c.zip'
PIN='7c13b59cce227a8fa0a8cf84dce08633b4e6ad5bb14a12a0cd1dce62e935aa22'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r133/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r134').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R133','ContinuoNet R134'),('def round133(','def round134('),
        (' = round133\n',' = round133 = round134\n'),
        ('verified23 = verified133 =','verified23 = verified134 = verified133 ='),("model='R133'","model='R134'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R133'","trace['model']!='R134'")
    edit(st,'untreated R133 reference','untreated R134 reference')
    (p/'r134/start134.py').write_bytes((D/'start134.py').read_bytes())
    bridge=p/'r029/join29.py'
    edit(bridge,"                    first=read(*args,**kw)","""                    early=None
                    try:first=read(*args,**kw)
                    except decline as error:
                        if state is None or projection is not None or not rehearse43.ordinary(kw):raise
                        from r134 import start134
                        first,early=start134.retry(error,state,continuation.get('keep'),read,args,kw,layout)""")
    edit(bridge,"                    elif resolve:result['entry129']=entrance129.heard(value,result)",
         """                    elif resolve or early:result['entry129']=entrance129.heard(value,result)
                    if early:result['early134']=early""")
    edit(bridge,"                        if state and mode!='ordinary':","                        if state and (mode!='ordinary' or (early and delay)):")
    edit(bridge,"canlead=(state and not rehearse and projection is None and\n                         not any(kw.get(k) is not None for k in ('stroke','pince','opening','upper','study')))",
         "canlead=(state and not rehearse and projection is None and rehearse43.ordinary(kw))")
    doc=p/'README.md'
    doc.write_text("# R134 · Reach the suspension when the first draft lacks a preparation.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'134')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r134/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
