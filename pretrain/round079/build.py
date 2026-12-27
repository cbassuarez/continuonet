"""Build R079 from the pinned R078 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round078/player-e1629b0c8032.zip'
PIN='ccb461e93bdd6b108505cdcd2e7ad68fd84fc7b614b204248b013e6ee6ef3409'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r078/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r079').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R078','ContinuoNet R079'),('def round078(','def round079('),
        (' = round078\n',' = round078 = round079\n'),
        ('verified23 = verified78 =','verified23 = verified79 = verified78 ='),("model='R078'","model='R079'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R078'","trace['model']!='R079'")
    edit(st,'untreated R078 reference','untreated R079 reference')
    # Return the native first pass to its original order, before either protected retry.
    root=L.parent/'round075/player-d7c9f2b4050f.zip'
    with zipfile.ZipFile(root)as old:source=old.read('r024/arrival24.py')
    assert sha256(source).hexdigest()=='d7efc1a6148e277e975df26450260babc6a7d9ba33c7407363291cc6d954c6f2'
    (p/'r024/arrival24.py').write_bytes(source)
    (p/'r079/reserve79.py').write_bytes((D/'reserve79.py').read_bytes())
    edit(reader,'                p=binds26.plan(p,packet,respond)',"""                p=binds26.plan(p,packet,respond)
                if independent and not marked:
                    from r079 import reserve79
                    p=reserve79.plan(p,packet,respond)""")
    doc=p/'README.md'
    doc.write_text("# R079 · Keep a planned approach\n\nTry a different preparatory finger only after the existing approach and binding plans have both failed.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'079')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r079/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
