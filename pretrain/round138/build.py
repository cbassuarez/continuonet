"""Build R138 from the pinned R137 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round137/player-c869c6e1a951.zip'
PIN='4abe5151a1239a40516cb1158839563d16ec8e8e9331083b87b93fa951c92e77'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r137/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r138').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R137','ContinuoNet R138'),('def round137(','def round138('),
        (' = round137\n',' = round137 = round138\n'),
        ('verified23 = verified137 =','verified23 = verified138 = verified137 ='),("model='R137'","model='R138'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R137'","trace['model']!='R138'")
    edit(st,'untreated R137 reference','untreated R138 reference')
    (p/'r138/evaded138.py').write_bytes((D/'evaded138.py').read_bytes())
    bridge=p/'r029/join29.py'
    edit(bridge,'from r137 import arrive137','from r137 import arrive137\nfrom r138 import evaded138')
    edit(bridge,'                        if extended:scope.enter_context(lead46.retry())',"""                        if extended:scope.enter_context(lead46.retry())
                        if mode=='evaded':scope.enter_context(evaded138.arrival(state,previous))""")
    edit(bridge,"                    if early:result['early134']=early","""                    if early:result['early134']=early
                    if mode=='evaded':result['evaded138']=evaded138.confirm(state,value,result)""")
    edit(bridge,"""                for mode,pinned,extended,resolve,shift in arrive137.trials(
                        options,state,first,continuation.get('keep'),failed):""","""                positions=arrive137.trials(options,state,first,continuation.get('keep'),failed)
                for mode,pinned,extended,resolve,shift in evaded138.trials(positions,canlead,state,first):""")
    doc=p/'README.md'
    doc.write_text("# R138 · Recover the deceptive arrival across the join.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'138')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r138/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
