"""Build the single R065 reader from the sealed R064 parent and upper entry model."""
from pathlib import Path
from hashlib import sha256
import sys,shutil,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round064/player-c956bab5dc95.zip'
PIN='279f8dfd319077a86c837b65039af0ca7eecd75c0ed16738a8218030f397d945'
def pinned(f,h):
    b=f.read_bytes()
    assert sha256(b).hexdigest()==h
    return b

def stage(p):
    pinned(BASE,PIN)
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r064/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    dest=p/'r065'
    dest.mkdir()
    result=json.loads(pinned(D/'size/results.json','5d7219dae0ff6d4db8dffca2e31aa6ae42a11a998f6b7d3aa66914ef5e0a55d4'))
    assert result['choice']=='cold-onset' and result['performance']['cold-onset-q']['passed']
    pinned(D/'size/onset65.json','304bd18c5f135c641ee0c24d693f3f4313437aa5e7f3821a1bd72bdc838f9846')
    assert sha256((D/'size/size65.py').read_bytes()).hexdigest()==json.loads((D/'size/trained.json').read_bytes())['pins']['size65.py']
    for name in ('size/size65.py','size/onset65.json','hand/entry65.py'):
        shutil.copyfile(D/name,dest/Path(name).name)
    reader=p/'reader.py'
    for a,b in [('ContinuoNet R064','ContinuoNet R065'),('def round064(','def round065('),
        ('round063 = round064','round063 = round064 = round065'),
        ('verified64 = verified63','verified65 = verified64 = verified63'),("model='R064'","model='R065'")]:
        edit(reader,a,b)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R064'","trace['model']!='R065'")
    edit(st,'untreated R064 reference','untreated R065 reference')
    motion=p/'r062/motion62.py'
    edit(motion,"    extra=[]","    from r065 import entry65")
    edit(motion,"    for j,(t,m)in enumerate(zip(times,pitches,strict=True)):\n        partners=[]",
        """    part,strike,entry=entry65.first(p,i,keys,bass,times,pitches,part,previous,history,draws[0])
    extra=[[int(times[0]),int(v)]for v in strike]
    for j,(t,m)in enumerate(zip(times,pitches,strict=True)):
        partners=strike if j==0 else []""")
    edit(motion,"dict(history62=history,extra62=extra","dict(history62=history,entry65=entry,extra62=extra")
    edit(motion,"len(group)==len(set(group))<=2","len(group)==len(set(group))<=(3 if j==0 else 2)")
    edit(motion,"            require(t in choices and 3<=group[1]-group[0]<=8,'unsupported vertical stroke')",
         """            if j==0:
                require(f.get('entry65') and group[-1]-group[0]<=12,'unsupported block')
            else:
                require(t in choices and 3<=group[1]-group[0]<=8,'unsupported vertical stroke')""")
    perf=p/'r054/perform54.py'
    edit(perf,'            leads=motion62.check(part,actual,measured)',
        """            from r065 import entry65
            entry65.check(p['seed'],j,part,ns,s,seq,measured,ms)
            leads=motion62.check(part,actual,measured)""")
    edit(perf,"                            closer=guide64.protect(q,flow)",
        """                            from r065 import entry65
                            closer=entry65.reduce_grip(q,flow) or guide64.protect(q,flow)""")
    note=p/'README.md'
    note.write_text('# R065 · Upper groups at a change of bass\n\nOne reader and a signed-byte entry law. All earlier credits apply.\n\n'+note.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'065')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r065/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
