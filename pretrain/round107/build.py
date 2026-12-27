"""Build R107 from the pinned R106 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round106/player-b395658cc482.zip'
PIN='d662a10136a6bd88c0b3ecb65c78c90eed461543e51d951f1b7b794e51113e5c'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r106/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r107').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R106','ContinuoNet R107'),('def round106(','def round107('),
        (' = round106\n',' = round106 = round107\n'),
        ('verified23 = verified106 =','verified23 = verified107 = verified106 ='),("model='R106'","model='R107'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R106'","trace['model']!='R107'")
    edit(st,'untreated R106 reference','untreated R107 reference')
    for name in ('inside107','search107'):
        (p/'r107'/(name+'.py')).write_bytes((D/(name+'.py')).read_bytes())
    path=p/'play.py'
    edit(path,'        kb.commit(chosen,i,end)','''        if not (probe or omitted or quiet):
            from r107 import inside107
            chosen=inside107.play(kb.right,i,chosen)
        kb.commit(chosen,i,end)''')
    path=p/'r054/perform54.py'
    edit(path,"        marks['roll']=section106.aggregate(flow,played)","""        marks['roll']=section106.aggregate(flow,played)
        from r107 import inside107
        inside=inside107.verify(p,flow,ms,ns,physical if request is not None else None)
        if inside:marks['inside107']=inside""")
    edit(path,"                supported=selected=None","""                from r107 import search107
                attempts=search107.options(roll,close,attempts,len(base['plans']))
                supported=selected=None""")
    edit(path,"                        if flow and not flow.get('rest69')","""                        if flow and 'runs106'in flow:continue
                        if flow and not flow.get('rest69')""")
    edit(path,"for k in ('roll','link'))","for k in ('roll','link','inside107'))")
    path=p/'r054/flow54.py'
    edit(path,"    request=section106.locate(request,j)","""    if getattr(s,'sixth19',None) or i in kb.cad.starts or i in kb.cad.land:
        p.log[-1]['reserve107']=True
    request=section106.locate(request,j)""")
    edit(p/'r106/section106.py',"if v.get('open106') or (j-1 in clear and v.get('prior')):",
        "if v.get('open106') or (j-1 in clear and v.get('prior') and not v.get('reserve107')):")
    edit(p/'r071/respond71.py',"'flow54','ending54','prior','meet69'","'flow54','ending54','prior','meet69','inside107'")
    # A voice-specific diminution keeps its rank tag in the actual action.
    edit(p/'r106/form106.py',"and n['kind']=='division'and (ticks(n['on']),n['m'])in keys)",
        "and n['kind'].startswith('diminution-') and (ticks(n['on']),n['m'])in keys)")
    doc=p/'README.md'
    doc.write_text("# R107 · Move free fingers around an occupied part inside a sectional roll, with bounded automatic repairs.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'107')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r107/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
