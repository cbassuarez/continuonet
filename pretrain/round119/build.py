"""Build R119 from the pinned R117 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round117/player-ec6459ab87dc.zip'
PIN='72958fb4eca2f32abfe51833de53b98aab8e41972150f21d89197e5a9d9b88a2'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r117/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r119').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R117','ContinuoNet R119'),('def round117(','def round119('),
        (' = round117\n',' = round117 = round119\n'),
        ('verified23 = verified117 =','verified23 = verified119 = verified117 ='),("model='R117'","model='R119'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R117'","trace['model']!='R119'")
    edit(st,'untreated R117 reference','untreated R119 reference')
    (p/'r119/dance119.py').write_bytes((D/'dance119.py').read_bytes())
    (p/'r119/pulse118.json').write_bytes((D.parent/'round118/pulse118.json').read_bytes())
    edit(reader,'from r113 import passage113','from r113 import passage113\nfrom r119 import dance119')
    edit(reader,'@passage113.invite','@dance119.invite\n@passage113.invite')
    edit(p/'play.py','            chosen=inside107.play(kb.right,i,chosen)',"""            chosen=inside107.play(kb.right,i,chosen)
            from r119 import dance119
            chosen=dance119.play(kb.right,i,chosen)""")
    edit(p/'play.py','    special=None;strand=[]',"""    if not (probe or quiet or omitted):
        from r119 import dance119
        dance119.anticipate(kb.right,i,stops,next_bass,line)
    special=None;strand=[]""")
    edit(p/'voice12.py','        masses=passage113.line(self,masses,cands)',"""        masses=passage113.line(self,masses,cands)
        from r119 import dance119
        masses=dance119.line(self,i,masses,cands)""")
    doc=p/'README.md'
    doc.write_text("# R119 · Let a free part answer the pulse.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'119')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r119/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
