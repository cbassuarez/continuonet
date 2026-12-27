"""Build R155 from the pinned R152 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round152/player-469bcc3bb45e.zip'
PIN='e719bafaa5dea100c9a5e84b8b321ec33bbfb16a05e901fa27e346089bd4034f'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r152/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r155').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R152','ContinuoNet R155'),('def round152(','def round155('),
        (' = round152\n',' = round152 = round155\n'),
        ('verified23 = verified152 =','verified23 = verified155 = verified152 ='),("model='R152'","model='R155'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R152'","trace['model']!='R155'")
    edit(st,'untreated R152 reference','untreated R155 reference')
    (p/'r155/move155.py').write_bytes((D/'move155.py').read_bytes())
    g=p/'r064/guide64.py'
    edit(g,"    if mode!='wave' or len(line)<9:return accepted(line,base,None)", """    if mode!='wave':
        from r155 import move155
        offer=move155.enter(p,i,bass,keys,times,line,base,contacts,tail,path,outgoing,mode,
            gate,final,articulate,shape,clear)
        if offer:
            sequence,trial,mark=offer
            sequence,trial,data=accepted(sequence,trial,None)
            data['move155']=mark
            return sequence,trial,data
        return accepted(line,base,None)
    if len(line)<9:return accepted(line,base,None)""")
    edit(g,"    number=part['route64']", """    if part.get('move155'):
        from r155 import move155
        return move155.check(seed,event,part,old)
    number=part['route64']""")
    f=p/'r054/perform54.py'
    edit(f,"                if plans and (not rolling or selected):","""                closingGrip=None
                if plans and (not rolling or selected):""")
    edit(f,"                            result,details=q,marks","""                            result,details=q,marks
                            closingGrip=grip""")
    edit(f,"                if explicit or plans:", """                from r155 import move155
                if move155.wanted(result,selected) and details.get('roll'):
                    last=details.get('ending',{}).get('mode')
                    try:
                        with move155.trial(),flow54.plan(selected,last) as adjusted,landing63.plan(base,selected,request),tie68.retain(closingGrip):
                            alternate=read(*args,**kw)
                        if move155.changed(alternate):
                            prior=None
                            if last and (adjusted or closingGrip):
                                with move155.trial(),flow54.plan(selected,None),landing63.plan(base,selected,request):
                                    prior=read(*args,**kw)
                                verify(base,prior,selected,None,request)
                            check=verify(base,alternate,selected,last,request,prior)
                            move155.preserve(result,alternate,details,check)
                            result,details=alternate,check
                    except (ValueError,AssertionError) as exc:
                        reason.append('moving answer declined '+str(exc)[:90])
                if explicit or plans:""")
    doc=p/'README.md'
    doc.write_text("# R155 · Try an answering motion inside a long repeating gesture.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'155')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r155/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
