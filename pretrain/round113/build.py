"""Build R113 from the pinned R111 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round111/player-710a3d410f66.zip'
PIN='116e4819fa6aec9f3859078b282a262fe8ca226b130862b94191b130022d04a6'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r111/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r113').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R111','ContinuoNet R113'),('def round111(','def round113('),
        (' = round111\n',' = round111 = round113\n'),
        ('verified23 = verified111 =','verified23 = verified113 = verified111 ='),("model='R111'","model='R113'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R111'","trace['model']!='R113'")
    edit(st,'untreated R111 reference','untreated R113 reference')
    for k,pin in {'activity112.py':'e5ad030f751cce521dade7e42ecaa46ac3b4b077ea24438251725c0cb3fae379','span112.py':'352a8f2b876bddb4e39f6e2a3aee1cb9e0805c2043dbaedb0b7f51c7c8af067e'}.items():
        data=(D.parent/'round112'/k).read_bytes()
        assert sha256(data).hexdigest()==pin
        (p/'r113'/k).write_bytes(data)
    (p/'r113/passage113.py').write_bytes((D/'passage113.py').read_bytes())
    edit(reader,'from r110 import prefix110','from r110 import prefix110\nfrom r113 import passage113')
    edit(reader,'@prefix110.remember','@prefix110.remember\n@passage113.invite')
    edit(p/'voice15.py','        adapted,x=self.offer(z,X)',"""        from r113 import passage113
        adapted,x=self.offer(passage113.entry(self,i,z,scale),X)""")
    edit(p/'voice12.py','            if np.random.default_rng([self.seed,883,i]).random()>min(1.,probability):',"""            from r113 import passage113
            probability=passage113.space(self,probability)
            if np.random.default_rng([self.seed,883,i]).random()>min(1.,probability):""")
    edit(p/'voice12.py','        gate,preserve=intent83.division(i,cands,self.choose12(i,0,base,context))',"""        from r113 import passage113
        base=passage113.divide(self,base,cands)
        gate,preserve=intent83.division(i,cands,self.choose12(i,0,base,context))""")
    edit(p/'voice12.py','        self.pending110=None','        masses=passage113.line(self,masses,cands)\n        self.pending110=None')
    edit(p/'voice15.py','        info=self.log[-1].copy();reject=[]',"""        from r113 import passage113
        info=self.log[-1].copy();reject=[]
        if passage113.space_for_hand(self,i,line,probe):line=[]""")
    doc=p/'README.md'
    doc.write_text("# R113 · A measured passage follows the upper attacks through a section and yields at the arrival.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'113')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r113/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
