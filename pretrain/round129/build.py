"""Build R129 from the pinned R128 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round128/player-0fbf6b04dca6.zip'
PIN='3165113a045bc7e43dad411a3786aa049043cd346883b52ebfa8c353cb7b63ba'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r128/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r129').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R128','ContinuoNet R129'),('def round128(','def round129('),
        (' = round128\n',' = round128 = round129\n'),
        ('verified23 = verified128 =','verified23 = verified129 = verified128 ='),("model='R128'","model='R129'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R128'","trace['model']!='R129'")
    edit(st,'untreated R128 reference','untreated R129 reference')
    (p/'r129/entrance129.py').write_bytes((D/'entrance129.py').read_bytes())
    bridge=p/'r029/join29.py'
    edit(bridge,'from types import SimpleNamespace','from types import SimpleNamespace\nfrom r129 import entrance129')
    edit(bridge,'def approach(state,thin):','def approach(state,thin,resolve=False):')
    edit(bridge,'            layout(p,state,protect)',"""            if resolve:entrance129.through(p,state,protect,layout)
            else:layout(p,state,protect)""")
    edit(bridge,"scope.enter_context(approach(state,mode=='thin'))","scope.enter_context(approach(state,mode=='thin',resolve))")
    edit(bridge,'                for mode,pinned,extended in lead46.trials(jobs,rehearse,pivots,first,required):',
         """                ordinary=lead46.trials(jobs,rehearse,pivots,first,required)
                for mode,pinned,extended,resolve in entrance129.trials(ordinary,state,first,continuation.get('keep')):""")
    edit(bridge,'                    result=judge(value,continuation,state,projection)\n                    return value,result',
         """                    result=judge(value,continuation,state,projection)
                    if resolve:result['entry129']=entrance129.heard(value,result)
                    return value,result""")
    edit(bridge,"                        if extended:refusals[-1]['lead46']=True","""                        if extended:refusals[-1]['lead46']=True
                        if resolve:refusals[-1]['entry129']=True""")
    doc=p/'README.md'
    doc.write_text("# R129 · Carry the written suspension into its resolution at the entrance.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'129')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r129/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
