"""Build R164 from the pinned R161 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round161/player-b1cf39b7f205.zip'
PIN='c3d4179fa0319466d22b705562dafa498472a904ceaae7efd468ee6d6cc70f58'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r161/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r164').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R161','ContinuoNet R164'),('def round161(','def round164('),
        (' = round161\n',' = round161 = round164\n'),
        ('verified23 = verified161 =','verified23 = verified164 = verified161 ='),("model='R161'","model='R164'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R161'","trace['model']!='R164'")
    edit(st,'untreated R161 reference','untreated R164 reference')
    for name in ('answer164.py','stroke164.py'):
        (p/'r164'/name).write_bytes((D/name).read_bytes())
    g=p/'r054/flow54.py'
    edit(g,"        return bass+carry160.adjust(p,i,bass,keys,selected,part)",
    """        part=carry160.adjust(p,i,bass,keys,selected,part)
        from r164 import answer164
        return bass+answer164.place(p,i,bass,keys,selected,part)""")
    q=p/'r062/motion62.py'
    edit(q,"        require(m in group and len(group)==len(set(group))<=(3 if j==0 else 2),'invalid lead or chord')",
    """        w=f.get('reply164',{}).get('window')
        if w and w[1]==9 and j==w[0]+3:
            require(len(group)==len(set(group))==3 and m in group and group[-1]-group[0]<=9 and
                    t not in choices and m==leads[j-1][1]==leads[j+1][1],'incomplete chord on the turn')
            measured.append(group)
            continue
        require(m in group and len(group)==len(set(group))<=(3 if j==0 else 2),'invalid lead or chord')""")
    h=p/'r054/perform54.py'
    edit(h,'            repeats=set()','            repeats=set()\n            returns=set()')
    edit(h,"                brush69.verify(p['seed'],j,part,seq,ns,round(ms(a,a+1)*960000),a,b,repeats)",
    """                mpb=round(ms(a,a+1)*960000)
                if 'reply164'in part:
                    from r164 import stroke164
                    prior,restored=stroke164.audit(p['seed'],j,part,ns,s['voicing'],mpb,a,b,returns)
                    brush69.verify(p['seed'],j,prior,seq,restored,mpb,a,b,repeats)
                else:
                    brush69.verify(p['seed'],j,part,seq,ns,mpb,a,b,repeats)""")
    edit(h,"(t,m) in repeats or bridge","(t,m) in repeats or (t,m) in returns or bridge")
    edit(h,"                if explicit or plans:\n                    trace=result['round024']",
    """                if details.get('roll',{}).get('mode')=='wave':
                    from r164 import answer164
                    for answer in answer164.passages(result,details['roll']):
                        last=details.get('ending',{}).get('mode')
                        try:
                            with answer164.rehearse(answer,result),flow54.plan(selected,last) as fixed,landing63.plan(base,selected,request),tie68.retain(closingGrip):
                                changed=read(*args,**kw)
                            prior=None
                            if last and (fixed or closingGrip):
                                with answer164.rehearse(answer,result),flow54.plan(selected,None),landing63.plan(base,selected,request):
                                    prior=read(*args,**kw)
                                verify(base,prior,selected,None,request)
                            check=verify(base,changed,selected,last,request,prior)
                            answer164.preserve(result,changed,answer,details,check)
                        except (ValueError,AssertionError) as exc:
                            reason.append('upper return declined '+str(exc)[:90])
                        else:
                            result,details=changed,check
                            break
                if explicit or plans:
                    trace=result['round024']""")
    doc=p/'README.md'
    doc.write_text("# R164 · Let the reversing sweep answer through a full block.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'164')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r164/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
