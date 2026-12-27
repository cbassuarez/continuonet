"""Build R128 from the pinned R127 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round127/player-1afa54dfd3b5.zip'
PIN='567c4e452c453ef4835c5c8e76f4bc7c6c4954775b4374bdd23cdc9be25e9220'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r127/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r128').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R127','ContinuoNet R128'),('def round127(','def round128('),
        (' = round127\n',' = round127 = round128\n'),
        ('verified23 = verified127 =','verified23 = verified128 = verified127 ='),("model='R127'","model='R128'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R127'","trace['model']!='R128'")
    edit(st,'untreated R127 reference','untreated R128 reference')
    player=p/'play.py'
    edit(player,'    kb=Bed();kb.last_rare=-100;kb.solo=None',"""    kb=Bed();kb.last_rare=-100;kb.solo=None
    kb.events128=[]
    chosen=getattr(env,'events128',None)""")
    edit(player,"        if protected42:y=protected42[0]","""        if protected42:y=protected42[0]
        if chosen is not None:y=chosen[k][0]""")
    edit(player,"        if protected42:mode=protected42[1]","""        if protected42:mode=protected42[1]
        if chosen is not None:mode=chosen[k][1]
        kb.events128.append((int(y),mode))""")
    space=p/'r127/space127.py'
    edit(space,"    env.space127=frozenset(which)","""    env.space127=frozenset(which)
    env.clock33=[mpb for tick,mpb in current.right.tempo15]
    env.events128=current.events128
    if len(env.clock33)!=len(env.score)or len(env.events128)!=len(env.score):return""")
    edit(space,'or p.env.carry[i]or p.env.leave[i]or p.env.enter[i]','or p.env.carry[i]or p.env.leave[i]')
    edit(p/'r122/speak122.py','    fixed=commit34.promises(p.log)',"""    if space127.allowed(p,i):protected=protected|e.enter[i]
    fixed=commit34.promises(p.log)""")
    doc=p/'README.md'
    doc.write_text("# R128 · Keep the pace and other hands fixed during the second grip trial.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'128')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r128/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
