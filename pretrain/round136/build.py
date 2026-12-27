"""Build R136 from the pinned R135 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round135/player-50e49351f7a0.zip'
PIN='143fce22f85fd2e088fcd12fee30e5af16039b5164c019b513f39b6a1c26e28a'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r135/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r136').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R135','ContinuoNet R136'),('def round135(','def round136('),
        (' = round135\n',' = round135 = round136\n'),
        ('verified23 = verified135 =','verified23 = verified136 = verified135 ='),("model='R135'","model='R136'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R135'","trace['model']!='R136'")
    edit(st,'untreated R135 reference','untreated R136 reference')
    (p/'r136/preview136.py').write_bytes((D/'preview136.py').read_bytes())
    bridge=p/'r029/join29.py'
    edit(bridge,'from r135 import debt135','from r135 import debt135\nfrom r136 import preview136')
    edit(bridge,'                    early=None','                    early=preview=None')
    edit(bridge,"""                        if state is None or projection is not None or not rehearse43.ordinary(kw):raise
                        from r134 import start134
                        first,early=start134.retry(error,state,continuation.get('keep'),read,args,kw,layout)""",
         """                        if projection is not None or not rehearse43.ordinary(kw):raise
                        from r134 import start134
                        try:
                            if state is None:raise error
                            first,early=start134.retry(error,state,continuation.get('keep'),read,args,kw,layout)
                        except decline:
                            first,preview=preview136.retry(error,continuation.get('keep'),read,args,kw)""")
    edit(bridge,"                    if early:result['early134']=early",
         """                    if early:result['early134']=early
                    if preview:result['preview136']=preview136.heard(value,preview,result)""")
    doc=p/'README.md'
    doc.write_text("# R136 · Prepare the lookahead without remembering it as played.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'136')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r136/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
