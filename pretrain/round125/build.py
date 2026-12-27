"""Build R125 from the pinned R123 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round123/player-147b893cac64.zip'
PIN='a42a614f98ca97c0e5a5ec71f5e1e8df78a9546dcfdbdbacd81be4bccb8ee76e'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r123/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r125').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R123','ContinuoNet R125'),('def round123(','def round125('),
        (' = round123\n',' = round123 = round125\n'),
        ('verified23 = verified123 =','verified23 = verified125 = verified123 ='),("model='R123'","model='R125'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R123'","trace['model']!='R125'")
    edit(st,'untreated R123 reference','untreated R125 reference')
    voice=p/'voice15.py'
    edit(voice,"""        selected=i not in self.omit
        if self.window122 is not None:
            line=[];mode='hold';rare=False
            self.omit.add(i)""","""        if self.window122 is not None:
            line=[];mode='hold';rare=False""")
    edit(voice,"""        if self.window122 is not None and selected and not self.log[-1].get('simplified'):
            self.omit.discard(i)
""",'')
    edit(voice,"        if i in self.omit:return events","        if i in self.omit or getattr(self,'window122',None) is not None:return events")
    edit(p/'play.py',"""    omitted = i in getattr(kb.right, 'omit', ())""","""    omitted = i in getattr(kb.right, 'omit', ())
    # A planned acoustic renewal can yield to a section. A true omission cannot.
    withhold_roll=quiet or probe or omitted
    omitted=omitted or getattr(kb.right,'window122',None)is not None""")
    edit(p/'play.py',"flow54.offer(kb.right,i,events,quiet or probe or omitted)","flow54.offer(kb.right,i,events,withhold_roll)")
    doc=p/'README.md'
    doc.write_text("# R125 · Preserve the full section when a held grip can also speak.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'125')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r125/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
