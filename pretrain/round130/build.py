"""Build R130 from the pinned R129 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round129/player-83ffc86c6c75.zip'
PIN='aee60876dc3122a03b0288d97a5bed34d72613b649734a2d1fedde1bf13ec8bf'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r129/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r130').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R129','ContinuoNet R130'),('def round129(','def round130('),
        (' = round129\n',' = round129 = round130\n'),
        ('verified23 = verified129 =','verified23 = verified130 = verified129 ='),("model='R129'","model='R130'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R129'","trace['model']!='R130'")
    edit(st,'untreated R129 reference','untreated R130 reference')
    (p/'r130/lead130.py').write_bytes((D/'lead130.py').read_bytes())
    bridge=p/'r029/join29.py'
    edit(bridge,'from r129 import entrance129','from r129 import entrance129\nfrom r130 import lead130')
    edit(bridge,'def reset(base,plan):','def reset(base,plan,preparing=False):')
    edit(bridge,'-set(e.carry[i])-set(e.leave[i])','-set(e.carry[i])\n        if not preparing:free-=set(e.leave[i])')
    edit(bridge,'                    result=judge(value,continuation,state,projection)\n                    if resolve:',
         """                    try:result=judge(value,continuation,state,projection)
                    except ValueError as err:
                        if (canlead and not delay and str(err)=='No continuous hand within 80 ms'):
                            lead130.offer(pending,state,value,continuation.get('keep'),
                                          (mode,pinned,extended,resolve),portion,postponement)
                        raise
                    if shift:lead130.confirm(shift,value,result,only_support)
                    elif resolve:""")
    edit(bridge,"                for mode,pinned,extended,resolve in entrance129.trials(ordinary,state,first,continuation.get('keep')):",
         """                paths=entrance129.trials(ordinary,state,first,continuation.get('keep'))
                canlead=(state and not rehearse and projection is None and
                         not any(kw.get(k) is not None for k in ('stroke','pince','opening','upper','study')))
                pending=[]
                for mode,pinned,extended,resolve,shift in lead130.trials(paths,pending):""")
    edit(bridge,'                            p,outcome=attempt(mode)\n                        if rehearse:',
         """                            p,outcome=attempt(mode,(shift[0],shift[1],True) if shift else None)
                        if rehearse:""")
    edit(bridge,"                        if resolve:refusals[-1]['entry129']=True","""                        if resolve:refusals[-1]['entry129']=True
                        if shift:refusals[-1]['lead130']=True""")
    edit(bridge,"                    if outcome['pause_ms'] and projection is None:","                    if not shift and outcome['pause_ms'] and projection is None:")
    edit(bridge,"                    if whole and required:\n                        supported=","                    if not shift and whole and required:\n                        supported=")
    doc=p/'README.md'
    doc.write_text("# R130 · Let the bass arrive while the right hand travels.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'130')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r130/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
