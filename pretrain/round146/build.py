"""Build R146 from the pinned R145 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round145/player-c13622e6ed82.zip'
PIN='aae465ac5c6e958bdb60a2390c5a7d4a54111aa9474a6bc5988dc9a758e02a9d'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r145/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r146').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R145','ContinuoNet R146'),('def round145(','def round146('),
        (' = round145\n',' = round145 = round146\n'),
        ('verified23 = verified145 =','verified23 = verified146 = verified145 ='),("model='R145'","model='R146'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R145'","trace['model']!='R146'")
    edit(st,'untreated R145 reference','untreated R146 reference')
    (p/'r146/answer146.py').write_bytes((D/'answer146.py').read_bytes())
    edit(p/'r122/speak122.py','    return renew117.renew(p,i,events)',"""    elif getattr(p.env,'retained143',None):
        from r146 import answer146
        trial=answer146.offer(p,i,events,_request.get(),renew)
        if trial is not None:return trial
    return renew117.renew(p,i,events)""")
    doc=p/'README.md'
    doc.write_text("# R146 · Renew a fading approach with the free fingers before resolving.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'146')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r146/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
