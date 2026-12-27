"""Build R088 from the pinned R087 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round087/player-1976effff8d0.zip'
PIN='d52817a13e5b6daa1068b223e666b5b62a50be32af924cfd111edeca03cc9396'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r087/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r088').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R087','ContinuoNet R088'),('def round087(','def round088('),
        (' = round087\n',' = round087 = round088\n'),
        ('verified23 = verified87 =','verified23 = verified88 = verified87 ='),("model='R087'","model='R088'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R087'","trace['model']!='R088'")
    edit(st,'untreated R087 reference','untreated R088 reference')
    (p/'r088/provision88.py').write_bytes((D/'provision88.py').read_bytes())
    edit(p/'r080/arrival80.py',"        continue85.remember(state,base)","""        continue85.remember(state,base)
        state.assignments=base['fingering']['assignments']""")
    edit(p/'voice12.py',"        if accepted:return resolve56.lengthen(self,i,bed,proposal)","""        if accepted and 'continuation86'in row:
            from r088 import provision88
            if not provision88.accepted(self,i,bed):
                previous['withdrawn88']=row['continuation86']
                accepted=False
        if accepted:return resolve56.lengthen(self,i,bed,proposal)""")
    doc=p/'README.md'
    doc.write_text("# R088 · Use the actual earlier hand when a held key returns.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'088')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r088/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
