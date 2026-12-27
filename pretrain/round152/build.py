"""Build R152 from the pinned R151 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round151/player-41e5e991e5ec.zip'
PIN='de28f87b1cd19c22ca6d36d770ab49b7c6caf33a4f2ad9edd603b2d9dcd17ef7'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r151/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r152').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R151','ContinuoNet R152'),('def round151(','def round152('),
        (' = round151\n',' = round151 = round152\n'),
        ('verified23 = verified151 =','verified23 = verified152 = verified151 ='),("model='R151'","model='R152'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R151'","trace['model']!='R152'")
    edit(st,'untreated R151 reference','untreated R152 reference')
    (p/'r152/entrance152.py').write_bytes((D/'entrance152.py').read_bytes())
    edit(p/'r127/space127.py','    env.pairs140={}',"""    env.pairs140={}
    if later and getattr(hand.env,'retained143',None):
        from r152 import entrance152
        env.entrance152=entrance152.remember(hand,later)""")
    edit(p/'play.py','            chosen=speak122.before(kb.right,i,chosen)',"""            chosen=speak122.before(kb.right,i,chosen)
            if getattr(env,'entrance152',None):
                from r152 import entrance152
                chosen=entrance152.propose(kb.right,i,chosen)""")
    doc=p/'README.md'
    doc.write_text("# R152 · Keep the scheduled spread after a renewed fifth.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'152')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r152/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
