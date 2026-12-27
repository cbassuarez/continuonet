"""Build R095 from the pinned R094 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round094/player-ca8ab2ee96fc.zip'
PIN='a65bbf12f93acd33417ef28c5e244108c6ec74389ba4652cd1d752503d876de0'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r094/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r095').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R094','ContinuoNet R095'),('def round094(','def round095('),
        (' = round094\n',' = round094 = round095\n'),
        ('verified23 = verified94 =','verified23 = verified95 = verified94 ='),("model='R094'","model='R095'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R094'","trace['model']!='R095'")
    edit(st,'untreated R094 reference','untreated R095 reference')
    root=p/'r092'
    s=json.loads((D/'span.json').read_bytes())
    for path,k in [(D/'PLAN.md','plan'),(D/'span95.py','code'),(D.parent/'round092/choice.json','base')]:
        assert sha256(path.read_bytes()).hexdigest()==s[k]
    target=root/'bite92.json'
    fit=json.loads(target.read_bytes())
    fit['capMs']=s['capMs']
    target.write_text(json.dumps(fit,indent=1)+'\n')
    edit(root/'room92.py',"""    return tuple(math.exp(g)*.001 for g in x['log_ms'])""",
"""    return (*[math.exp(g)*.001 for g in x['log_ms']],x['capMs']*.001)""")
    edit(root/'room92.py',"""    if room<=0 or not .022<skew<first:return None
    ref,back=normal""","""    ref,back,span=normal
    # A broad roll must not borrow a whole extra beat for a short neighbor.
    room=min(room,span-(first+second))
    if room<=0 or not .022<skew<first:return None""")
    doc=p/'README.md'
    doc.write_text("# R095 · Give a spreading chord time within one short turn.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'095')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r095/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
