"""Build R117 from the pinned R115 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round115/player-bf8c2b1df795.zip'
PIN='a8c2a77dfff2da156718c44f06b38aa9db337d73fc20e63afeb01e1aade080c3'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r115/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r117').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R115','ContinuoNet R117'),('def round115(','def round117('),
        (' = round115\n',' = round115 = round117\n'),
        ('verified23 = verified115 =','verified23 = verified117 = verified115 ='),("model='R115'","model='R117'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R115'","trace['model']!='R117'")
    edit(st,'untreated R115 reference','untreated R117 reference')
    (p/'r117/renew117.py').write_bytes((D/'renew117.py').read_bytes())
    chart=json.loads((D.parent/'round116/decay.json').read_bytes())
    (p/'r117/ring.json').write_text(json.dumps({m:r['last30']for m,r in chart['keys'].items()},sort_keys=True)+'\n')
    edit(p/'play.py','        kb.commit(chosen,i,end)',"""        if not probe:
            from r117 import renew117
            chosen=renew117.renew(kb.right,i,chosen)
        kb.commit(chosen,i,end)""")
    doc=p/'README.md'
    doc.write_text("# R117 · Let a free finger return on a fading repeated bass.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'117')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r117/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
