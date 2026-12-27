"""Build R157 from the pinned R156 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round156/player-234f225e4888.zip'
PIN='77bba86ed7c3d9bcc08a9f6b3251bcacc4a1701d175859334a5f07a80c1c95f6'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r156/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r157').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R156','ContinuoNet R157'),('def round156(','def round157('),
        (' = round156\n',' = round156 = round157\n'),
        ('verified23 = verified156 =','verified23 = verified157 = verified156 ='),("model='R156'","model='R157'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R156'","trace['model']!='R157'")
    edit(st,'untreated R156 reference','untreated R157 reference')
    (p/'r157/octave157.py').write_bytes((D/'octave157.py').read_bytes())
    m=p/'r155/move155.py'
    edit(m,'from r156 import ring156','from r156 import ring156\nfrom r157 import octave157')
    edit(m,"    offers=list(replies(seq,a,b,words,forecast))","""    keys=set(words[0])
    offer=octave157.replies if len(keys)==3 and max(keys)-min(keys)==12 and len(set(seq[a:b]))==3 else replies
    offers=list(offer(seq,a,b,words,forecast))""")
    edit(m,"        if not spans:continue","        if not spans or not octave157.safe(line,seq):continue")
    edit(m,"    require(spans and mark==dict(try155=k,answers=spans) and proposal==seq and","""    require(spans and mark==dict(try155=k,answers=spans) and proposal==seq and
            octave157.safe(guide,seq) and""")
    doc=p/'README.md'
    doc.write_text("# R157 · Answer an octave grip with a shorter return.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'157')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r157/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
