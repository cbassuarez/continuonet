"""Build R133 from the pinned R132 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round132/player-a0c19972ce39.zip'
PIN='4efa62ca00bbaae05a4df1726f8498894ea87353e6985aca3555c9c11379962f'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r132/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r133').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R132','ContinuoNet R133'),('def round132(','def round133('),
        (' = round132\n',' = round132 = round133\n'),
        ('verified23 = verified132 =','verified23 = verified133 = verified132 ='),("model='R132'","model='R133'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R132'","trace['model']!='R133'")
    edit(st,'untreated R132 reference','untreated R133 reference')
    (p/'r133/plan133.py').write_bytes((D/'plan133.py').read_bytes())
    lead=p/'r130/lead130.py'
    edit(lead,"    for move,option,base,plan,need in sorted(pending,key=lambda r:r[0]):\n        yield *option,(base,plan,need)",
         """    for fixed in (False,True):
        for _,option,base,plan,need in sorted(pending,key=lambda r:r[0]):
            yield *option,(base,plan,need,fixed)""")
    edit(lead,"    base,plan,need=request","    base,plan,need,fixed=request\n    if fixed:outcome['fixed133']=True")
    bridge=p/'r029/join29.py'
    edit(bridge,'                        if delay:\n                            scope.enter_context(reset(*delay))',
         """                        if shift:
                            from r133 import plan133
                            scope.enter_context(plan133.request(shift[0],shift[1],shift[3]))
                        if delay:
                            scope.enter_context(reset(*delay))""")
    edit(p/'voice12.py',"        on=[t+kb.ticks(x) for x in timing['on']];on[0]=a",
         """        if not i and not t and note is None:
            from r133 import plan133
            a,timing=plan133.initial(m,a,timing,kb)
        on=[t+kb.ticks(x) for x in timing['on']];on[0]=a""")
    edit(p/'play.py',"    chosen=getattr(env,'events128',None)","""    from r133 import plan133
    plan133.begin(env)
    chosen=getattr(env,'events128',None)""")
    doc=p/'README.md'
    doc.write_text("# R133 · Plan the time of the opening division with the incoming hand.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'133')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r133/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
