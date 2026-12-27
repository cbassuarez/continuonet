"""Build R110 from the pinned R107 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round107/player-c178a56ad4ef.zip'
PIN='ad39208b144043a25ccf7cc3d65fb750b2e5cd094637abdf49afdb88c7538dd4'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r107/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r110').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R107','ContinuoNet R110'),('def round107(','def round110('),
        (' = round107\n',' = round107 = round110\n'),
        ('verified23 = verified107 =','verified23 = verified110 = verified107 ='),("model='R107'","model='R110'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R107'","trace['model']!='R110'")
    edit(st,'untreated R107 reference','untreated R110 reference')
    fixed={
        'round098/law98.py':'da14ad9d927ba1cb7c9370e9f5e06a3fd5d5628bcd864f23913166c89050d2dc',
        'round098/pulse98.py':'cf587b77ef415b7e93b69d81f3bd7bb078d87e817c3a5ec5b4cb5a812d82d84e',
        'round099/codec99.py':'ce981a30162c50afd9a96d3354085e4a37a29258a334f43f11cc5aa248f207a1',
        'round108/pulse108.json':'3f126e5620ad216909a6681022d74290f41acc45cb8609f0063f0bf5c4f15ba4'}
    for path,pin in fixed.items():
        data=(D.parent/path).read_bytes()
        assert sha256(data).hexdigest()==pin
        (p/'r110'/Path(path).name).write_bytes(data)
    for name in ('divide110','prefix110'):
        (p/'r110'/(name+'.py')).write_bytes((D/(name+'.py')).read_bytes())
    edit(reader,'from r073 import notation73','from r073 import notation73\nfrom r110 import prefix110')
    edit(reader,'@notation73.shared','@notation73.shared\n@prefix110.remember')
    edit(p/'r029/join29.py','    if type(state)is dict:form106.validate(state)',"""    if type(state)is dict:
        form106.validate(state)
        from r110 import prefix110
        prefix110.validate(state)""")
    edit(p/'voice13.py','        j=int(np.argmax(z+rng.gumbel(size=len(z))))',"""        draw=z+rng.gumbel(size=len(z))
        if tag==11:self.pending110=draw
        j=int(np.argmax(draw))""")
    edit(p/'voice12.py','        idx=self.choose12(i,1,masses,X)','        self.pending110=None\n        idx=self.choose12(i,1,masses,X)')
    edit(p/'voice12.py','        if self.perform_choice(i,cands[idx],proposed):return proposed',"""        from r110 import divide110
        if divide110.perform(self,i,idx,cands,proposed,preserve is not None):return proposed""")
    doc=p/'README.md'
    doc.write_text("# R110 · Measured upper divisions can answer the completed pulses of this reading and its last eight bars of committed history. The 8,320-value forecast uses signed eight-bit matrix storage and a floating-point reader.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'110')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r110/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
