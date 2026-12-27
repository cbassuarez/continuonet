"""Make the grid-only ablation or the normal R056 reader from immutable R055."""
from pathlib import Path
from hashlib import sha256
import json,sys,shutil,zipfile,copy
D=Path(__file__).resolve().parent
ROOT=D.parents[1]
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
PIN='95d31be01ff55228a41f21bf22d17be493f66c6fa055c0afc652a1912dc9f91e'
PARENT=ROOT/'local/round055/player-f064816d40a2.zip'
WORK=ROOT/'local/round056'
def digest(path):return sha256(path.read_bytes()).hexdigest()
def stage(player,grid,raw):
    if digest(PARENT)!=PIN:raise ValueError('Unrecognized R055')
    with zipfile.ZipFile(PARENT) as z:
        files=json.loads(z.read('r055/manifest.json'))['files']
        z.extractall(player,sorted(files))
    if hashes(player)!=files:raise ValueError('Parent failed verification')
    results=json.loads((D/'pulse/results.json').read_bytes())
    assert results['approved'] and results['model']==digest(D/'pulse/pulse56.json')
    assert all(digest(D/'pulse'/k)==v for k,v in results['code'].items())
    dest=player/'r056'
    dest.mkdir()
    for f in ('shape56.py','pulse56.json'):shutil.copyfile(D/'pulse'/f,dest/f)
    reader=player/'reader.py'
    for before,after in [('ContinuoNet R055','ContinuoNet R056'),('def round055(','def round056('),
         ('round054 = round055','round054 = round055 = round056'),
         ('verified55 = verified54','verified56 = verified55 = verified54'),("model='R055'","model='R056'")]:
        edit(reader,before,after)
    stroke=player/'r024/strokes/strokes24.py'
    edit(stroke,"trace['model']!='R055'","trace['model']!='R056'")
    edit(stroke,'untreated R055 reference','untreated R056 reference')
    clock=player/'meter12.py'
    edit(clock,'''        self.unit=round(960*pulse(e.meter))
        self.period=round(e.meter/pulse(e.meter))''','''        from r056 import shape56
        self.compound=shape56.grouped(e.tag)
        self.unit=shape56.width(e.tag)
        self.period=max(1,round(e.meter*960/self.unit))
        self.offset=0
        self.segments={}''')
    edit(clock,'''        if s.cycle==self.cycle:return
        if self.cycle>=0:self.bank.append(dict(enumerate(self.history)))
        self.cycle=s.cycle
        self.start=self.width*self.cycle;self.history=[];self.attacks=[]''','''        # A partial bar must not lend its held notes or fraction of a beat
        # to a new downbeat. Match shortened sections by offset on return.
        t=round(s.t*960)
        if s.cycle==self.cycle:
            if s.beat or (t-self.start)%(self.period*self.unit)==0:return
        if self.cycle>=0:self.bank.append(dict(enumerate(self.history)))
        self.cycle=s.cycle
        self.start=t
        self.offset=t-self.width*self.cycle
        self.bank=self.segments.setdefault(self.offset,[])
        self.size=max(1,math.ceil((self.width-self.offset)/self.unit))
        self.history=[];self.attacks=[]''')
    if not grid:
        edit(player/'voice12.py','            return meter12.soft(z)','''            from r056 import shape56
            return meter12.soft(shape56.logits(L,history,mode_depth,z))''')
    edit(player/'r024/strokes/normalize24.py',"    width = round(PPQ*meter12.pulse(p['meter']))",
         "    from r056 import shape56\n    width = shape56.width(p)")
    edit(player/'r054/support54.py',"    half=max(1,tick(meter12.pulse(p['meter'])/2))",
         "    from r056 import shape56\n    half=max(1,round(shape56.width(p)/2))")
    edit(player/'r054/perform54.py',"        compound=str(p.get('time_signature')) in ('6/8','12/8','9/8')",
         "        from r056 import shape56\n        compound=shape56.grouped(p)")
    if not raw:
        shutil.copyfile(D/'resolve56.py',dest/'resolve56.py')
        edit(player/'r028/ground28.py','            cost=lambda v:sum(abs(m-n) for m,n in zip(v,old))',
             "            from r056 import resolve56\n            cost=resolve56.preference(e,k,y)")
        edit(player/'voice12.py','        if accepted:return proposal',
             "        from r056 import resolve56\n        if accepted:return resolve56.lengthen(self,i,bed,proposal)")
    intro=player/'README.md'
    note=b'Grid-only ablation. The pulse56 weights are disabled.\n\n' if grid else b''
    intro.write_bytes(note+(D/'PLAYER.md').read_bytes()+intro.read_bytes())

def build(grid,raw=False):
    path=seal(lambda p:stage(p,grid,raw),WORK,PIN,'056')
    archive=path.with_suffix('.zip')
    packed=archive.with_suffix('.packing')
    with zipfile.ZipFile(archive) as src,zipfile.ZipFile(packed,'w') as dst:
        for item in src.infolist():
            dst.writestr(copy.copy(item),src.read(item),compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    with zipfile.ZipFile(archive) as before,zipfile.ZipFile(packed) as after:
        assert before.namelist()==after.namelist()
        assert all(before.read(f)==after.read(f) for f in before.namelist())
    packed.replace(archive)
    result=dict(source=path.name,after_sha256=digest(archive),parent=PIN,size=archive.stat().st_size,
                files=len(hashes(path)),checkpoint=json.loads((path/'r056/manifest.json').read_bytes())['sha256'])
    out=D/'initial' if raw else D
    (out/('grid.json' if grid else 'candidate.json')).write_text(json.dumps(result,indent=1)+'\n')
    return path
if __name__=='__main__':
    assert all(a in ('--grid','--initial') for a in sys.argv[1:])
    print(build('--grid' in sys.argv,'--initial' in sys.argv))
