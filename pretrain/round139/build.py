"""Build R139 from the pinned R138 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round138/player-8575abb6b0a3.zip'
PIN='ed92e5a1e6f8259ea9f92a07d169ffc3150c073e740a4476bf17dee7cd40649b'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r138/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r139').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R138','ContinuoNet R139'),('def round138(','def round139('),
        (' = round138\n',' = round138 = round139\n'),
        ('verified23 = verified138 =','verified23 = verified139 = verified138 ='),("model='R138'","model='R139'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R138'","trace['model']!='R139'")
    edit(st,'untreated R138 reference','untreated R139 reference')
    # Some remote conflicts already clear before a new cadence grip is needed.
    edit(p/'voice15.py','            if closing and replay is None:',
         '            if (closing or deny) and replay is None:')
    space=p/'r127/space127.py'
    edit(space,'    if not state or p.env.organ or not p.closing15:return ()',
               '    if not state or p.env.organ or not p.deny15:return ()')
    edit(space,'    candidates=[]\n    for j in sorted(p.closing15):',"""    # Preserve the existing second trial whenever it had an eligible host.
    # A single additional class of opportunity can use an otherwise idle trial.
    remote={j for j,f in problems if isinstance(j,int)and f.get('hand')=='R'
            and f.get('reason')=='no_continuous_fingering' and j not in p.closing15}
    return earlier(p,state,bad,p.closing15)or earlier(p,state,bad,remote)

def earlier(p,state,bad,conflicts):
    candidates=[]
    for j in sorted(conflicts):""")
    edit(space,"        s['recovered']=True","""        s['recovered']=True
        if i+3 not in old.right.closing15:s['remote139']=True""")
    doc=p/'README.md'
    doc.write_text("# R139 · Retain the earlier sound when the later hand is settled.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'139')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r139/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
