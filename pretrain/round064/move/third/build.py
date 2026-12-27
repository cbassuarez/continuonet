"""Build the single R064 reader from the sealed R063 parent and fitted relative-motion model."""
from pathlib import Path
from hashlib import sha256
import sys,shutil,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round063/player-f935c7c44662.zip'
PIN='a2068bc661dc30e7e8d84a099da280ff324ffe9f15c7a521e0ff8212dda4e106'
def pinned(f,h):
    b=f.read_bytes()
    assert sha256(b).hexdigest()==h
    return b

def stage(p):
    pinned(BASE,PIN)
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r063/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    dest=p/'r064'
    dest.mkdir()
    result=json.loads(pinned(D/'line/results.json','7ed59a4f4c13724d0b95c3cee4ce3d1176f6207bb37db784d20d5b4258e8150c'))
    assert result['choice']=='long' and result['gates']['long-q']['passed']
    pinned(D/'line/line64.json','2a89d7ecbeb1f8b4af62122e71e8361e0875c8633cd1e36bceb3c885747f7693')
    assert sha256((D/'line/law64.py').read_bytes()).hexdigest()==json.loads((D/'line/trained.json').read_bytes())['pins']['law64.py']
    for name in ('line/law64.py','line/line64.json','move/guide64.py'):
        shutil.copyfile(D/name,dest/Path(name).name)
    reader=p/'reader.py'
    for a,b in [('ContinuoNet R063','ContinuoNet R064'),('def round063(','def round064('),
        ('round062 = round063','round062 = round063 = round064'),
        ('verified63 = verified62','verified64 = verified63 = verified62'),("model='R063'","model='R064'")]:
        edit(reader,a,b)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R063'","trace['model']!='R064'")
    edit(st,'untreated R063 reference','untreated R064 reference')
    edit(p/'voice12.py','        if len(set(pitches))<2:continue',
        """        if len(set(pitches))<2:continue
        # A single chord member struck in two octaves during a roll is
        # one repeated voice. Keep its strikes and metrical history. It
        # cannot initiate a separate melodic echo in the next figure.
        if row.get('flow54') and len({m%12 for m in pitches})==1:continue""")
    flow=p/'r054/flow54.py'
    edit(flow,'    import grips04','    from r064 import guide64')
    edit(flow,'''        part=articulate(times,p.b,pitches,kb,gate=gate,final=final)
        if not part:continue
        change54.shape(p,part,outgoing)
        if not clear_bass(p,i,part) or not grips04.feasible(p,i,bass+part):continue''',
        '''        variant=guide64.variants(p,i,bass,keys,times,pitches,previous,outgoing,request,gate,final,
                                 articulate,change54.shape,clear_bass)
        if not variant:continue
        pitches,part,contour=variant''')
    edit(flow,'dict(**request,**contacts,times=times','dict(**request,**contacts,**contour,times=times')
    perf=p/'r054/perform54.py'
    edit(perf,'            leads=motion62.check(part,actual,measured)',
        '''            leads=motion62.check(part,actual,measured)
            from r064 import guide64
            guide64.verify(p['seed'],j,part,seq)''')
    note=p/'README.md'
    note.write_text('# R064 · Direction inside a roll\n\nOne reader and a signed-byte motion law. All earlier credits apply.\n\n'+note.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'064')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r064/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
