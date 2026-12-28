"""Build R167 from the pinned R165 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round165/player-87834deebbb4.zip'
PIN='148e2c6cee226f148d0ed897449a0a308776179058c7251424d779447c817c7e'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r165/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r167').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R165','ContinuoNet R167'),('def round165(','def round167('),
        (' = round165\n',' = round165 = round167\n'),
        ('verified23 = verified165 =','verified23 = verified167 = verified165 ='),("model='R165'","model='R167'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R165'","trace['model']!='R167'")
    edit(st,'untreated R165 reference','untreated R167 reference')
    (p/'r167/named167.py').write_bytes((D/'named167.py').read_bytes())
    edit(p/'r029/join29.py','        prefix110.validate(state)',
         '        prefix110.validate(state)\n        from r167 import named167\n        named167.validate(state)')
    edit(p/'r121/phrase121.py',"""            body=cont['after']['body'];hand=body['physical']
            start=body['starts'][-1]
            if hand['cut']-start!=form106.at(t,b)-form106.at(t,a):return
            left=start+offset
            contacts=[(q['tick']-left,q['pitch'])for q in hand['rows']
                      if q['track']==2 and left<=q['tick']<left+width]""",
         """            from r167 import named167
            contacts=named167.contacts(cont['after']['body'],form106.at(t,b)-form106.at(t,a),offset,width)""")
    doc=p/'README.md'
    doc.write_text("# R167 · Recall the last named strain while joining from the present hand.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'167')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r167/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
