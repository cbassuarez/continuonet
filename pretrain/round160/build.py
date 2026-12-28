"""Build R160 from the pinned R158 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round158/player-2efcd9a4511e.zip'
PIN='81481d823890b83591624340356a2c8d5b2bad694a3a6cf8b6c5ffc2eff68c96'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r158/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r160').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R158','ContinuoNet R160'),('def round158(','def round160('),
        (' = round158\n',' = round158 = round160\n'),
        ('verified23 = verified158 =','verified23 = verified160 = verified158 ='),("model='R158'","model='R160'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R158'","trace['model']!='R160'")
    edit(st,'untreated R158 reference','untreated R160 reference')
    (p/'r160/carry160.py').write_bytes((D/'carry160.py').read_bytes())
    g=p/'r054/flow54.py'
    edit(g,"        return bass+part\n","""        from r160 import carry160
        return bass+carry160.adjust(p,i,bass,keys,selected,part)
""")
    h=p/'r069/brush69.py'
    edit(h,'    hold66.verify(seed,event,f,notes,mpb,a,b)',"""    hold66.verify(seed,event,f,notes,mpb,a,b)
    from r160 import carry160
    carry160.verify(f,notes,mpb,a,b)""")
    k=p/'r054/perform54.py'
    enter="""                                from r160 import carry160
                                wishes=carry160.wishes(alternate)
                                if wishes:
                                    try:
                                        with carry160.plan(wishes),move155.trial(result,position),flow54.plan(selected,last) as newflow,landing63.plan(base,selected,request),tie68.retain(closingGrip):
                                            supported=read(*args,**kw)
                                        prior=None
                                        if last and (newflow or closingGrip):
                                            with carry160.plan(wishes),move155.trial(result,position),flow54.plan(selected,None),landing63.plan(base,selected,request):
                                                prior=read(*args,**kw)
                                            verify(base,prior,selected,None,request)
                                        proof=verify(base,supported,selected,last,request,prior)
                                        carry160.preserve(result,alternate,supported,check,proof)
                                    except (ValueError,AssertionError) as exc:
                                        reason.append('carry declined '+str(exc)[:90])
                                    else:
                                        alternate,check=supported,proof
"""
    place='                                result,details=alternate,check'
    edit(k,place,enter+place)
    doc=p/'README.md'
    doc.write_text("# R160 · Keep a chord ringing through an answering gesture.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'160')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r160/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
