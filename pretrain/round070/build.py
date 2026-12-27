"""Pin R069 and let a recurring bass inform the normal right-hand decision."""
from pathlib import Path
from hashlib import sha256
import sys,shutil,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round069/player-1b6cb4b6af96.zip'
PIN='e33d76b7a045cabbdf245d8b275150643b2715a6f850fdc03bfb438536b1d1f0'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r069/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    dest=p/'r070'
    dest.mkdir()
    for module in ['motif70.py','phrase70.json']:shutil.copyfile(D/module,dest/module)
    reader=p/'reader.py'
    for a,b in [('ContinuoNet R069','ContinuoNet R070'),('def round069(','def round070('),
        ('round068 = round069','round068 = round069 = round070'),
        ('verified69 = verified68','verified70 = verified69 = verified68'),("model='R069'","model='R070'")]:
        edit(reader,a,b)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R069'","trace['model']!='R070'")
    edit(st,'untreated R069 reference','untreated R070 reference')
    edit(reader,'from r050 import style50','from r050 import style50\nfrom r070 import motif70')
    edit(reader,'@join29.linked(_LOCK,NoReading)','@motif70.bearing\n@join29.linked(_LOCK,NoReading)')
    edit(p/'voice12.py','        gate=self.choose12(i,0,base,context)',
        '        from r070 import motif70\n        base=motif70.bias(self,i,base)\n        gate=self.choose12(i,0,base,context)')
    note=p/'README.md'
    note.write_text('# R070 · Remember motion over a returning bass\n\nOne reader. At a two-bar return in 3/4 the deciding hand can hear a prior pulse in a transposed or displaced phrase. The shared ornament gate carries a signed 8-bit contribution from seven public-domain editions credited in r070/phrase70.json. All earlier credits apply.\n\n'+note.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'070')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r070/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
