"""Build R081 from the pinned R080 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round080/player-c5d323f32d5c.zip'
PIN='1bddfcb8eaba3caee07c9db6baa5ea067ae1805e04f8ce8bc01fd371be812437'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r080/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r081').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R080','ContinuoNet R081'),('def round080(','def round081('),
        (' = round080\n',' = round080 = round081\n'),
        ('verified23 = verified80 =','verified23 = verified81 = verified80 ='),("model='R080'","model='R081'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R080'","trace['model']!='R081'")
    edit(st,'untreated R080 reference','untreated R081 reference')
    (p/'r081/release81.py').write_bytes((D/'release81.py').read_bytes())
    body=p/'r080/arrival80.py'
    edit(body,"            except ValueError:raise exc from None","""            except ValueError as second:
                # Initial() can address a weak figure in this same attempt.
                if (second.args[:1]==('No verified reading',) and len(second.args)==2
                        and len(second.args[1])==1 and second.args[1][0].get('stage')=='coverage'):raise
                raise exc from None""")
    edit(body,"    def prefix(raw):return [r for r in raw[0]if r[0]<cut or r[3]!=2]", """    from r081 import release81
    changes=release81.confirm(before[0],after[0],targets,release81.cuts(base,targets))
    def prefix(raw):
        return [(x,changes.get((x,m),u)if h==2 else u,m,h)
                for x,u,m,h in raw[0] if x<cut or h!=2]""")
    edit(body,"    need(pinned(base['fingering']['assignments'])==pinned(state['assignments']),'changed earlier fingers')",
         """    earlier=[release81.expected(r,changes) for r in base['fingering']['assignments']]
    need(pinned(earlier)==pinned(state['assignments']),'changed earlier fingers')""")
    edit(p/'play.py',"""            events.append((t,respond71.bass(k,m,memory42.bass_end(k,m,stop)),m,'L',kind,True))""",
         """            from r081 import release81
            stop=respond71.bass(k,m,memory42.bass_end(k,m,stop))
            if kind=='bass':stop=release81.bass(t,m,stop)
            events.append((t,stop,m,'L',kind,True))""")
    doc=p/'README.md'
    doc.write_text("# R081 · Release into a sixth\n\nOnly the dispensable doubling comes up at the change of bass. Keep all earlier sounding time and protect the original key under its finger.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'081')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r081/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
