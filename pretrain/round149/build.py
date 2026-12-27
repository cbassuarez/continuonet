"""Build R149 from the pinned R148 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round148/player-57241faa420f.zip'
PIN='d15828b1f5d8437df621685d0a88e3c7a94d8ba0b54f9e1df0c802ebd7dbdfaa'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r148/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r149').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R148','ContinuoNet R149'),('def round148(','def round149('),
        (' = round148\n',' = round148 = round149\n'),
        ('verified23 = verified148 =','verified23 = verified149 = verified148 ='),("model='R148'","model='R149'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R148'","trace['model']!='R149'")
    edit(st,'untreated R148 reference','untreated R149 reference')
    inner=p/'r143/interior143.py'
    edit(inner,"        ground28.prove(base,trial,start,cfg['rh_options']['omit'])","""        omit=cfg['rh_options']['omit']
        try:
            ground28.prove(base,trial,start,omit)
        except ValueError as exc:
            if exc.args!=('Earlier action or left hand',):raise
            from r039 import hold39
            hold=hold39.extension(base,trial,start,i)
            ground28.prove(base,trial,start,omit,extension=hold)
            details['continued149']=hold""")
    outer=p/'r144/entire144.py'
    edit(outer,"    for key in ('clock','left','prior'):","""    hold=proof.get('continued149')
    if hold:
        from r039 import hold39
        cut=round(a['t']*960)
        require(hold==hold39.extension(first,trial,cut,i),'Open key changed')
        hold39.locked(first,trial,cut,hold)
        # Compare one forecast release. Both actual contact lists stay intact.
        old=(hold['tick'],hold['original'],hold['pitch'],2,hold['finger'])
        require(parent['prior'].count(old)==1,'Missing open key')
        parent['prior']=[(n[0],hold['end'],*n[2:])if n==old else n for n in parent['prior']]
    for key in ('clock','left','prior'):""")
    doc=p/'README.md'
    doc.write_text("# R149 · One still-open seventh may wait through an internal arrival.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'149')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r149/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
