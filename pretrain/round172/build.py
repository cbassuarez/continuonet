"""Build R172 from the pinned R167 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round167/player-d1a9a0eaa674.zip'
PIN='bafd476796cacc2271b9540b4e5d3b2cd185413ad2664d59e2ea288ba94f56d3'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r167/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r172').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R167','ContinuoNet R172'),('def round167(','def round172('),
        (' = round167\n',' = round167 = round172\n'),
        ('verified23 = verified167 =','verified23 = verified172 = verified167 ='),("model='R167'","model='R172'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R167'","trace['model']!='R172'")
    edit(st,'untreated R167 reference','untreated R172 reference')
    for file,expected in {
      'round168/plain168.py':'c6b0a519ce7c15fd71688eebce7f8afd6708f80157a16c3279ee7d5822c1bb94',
      'round168/stage168.py':'7b67cb4f702f7806f85e2f11f13fa34e6b8ad7457fb302ca93541155c79e79bc',
      'round169/bar169.json':'14a1eac52a6b224f99fc458adaf91dd1768241854600c8420eeb300f46c077e2',
      'round169/bar169.py':'61841d7b2a9785a33cf2e7c4a95a6078a487ad32ef1bc08caa304163e87f2974',
      'round170/couple170.py':'0cae734b1681c5f27fb575fb3107913b93ee283f6be053356e0d6a30c5e9ac08',
      'round170/dispatch170.py':'bfb5e292c07f1cf797b1d90adcf8df57c8b40b2e4879522b8eeb6b2feb9666cd',
      'round172/stage172.py':'3c7167958e56aa11a3ff659b9bd5effc71de1386cecacfbde4be72cc7c3ff55e',
      'round172/prepare172.py':'b79330d6363881a08bb14faa7e72f235d3b8e418df6ce483f70a2f2c24749c80',
    }.items():
        assert sha256((D.parent/file).read_bytes()).hexdigest()==expected,file
    from round168 import stage168
    from round172 import stage172
    stage168.stage(p,edit)
    stage172.preparation(p,edit)
    stage172.gestures(p,edit)
    doc=p/'README.md'
    doc.write_text("# R172 · Literal supporting harmonies, held suspensions and inflected returns.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'172')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r172/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
