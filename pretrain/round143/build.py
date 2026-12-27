"""Build R143 from the pinned R142 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round142/player-0415f2bcf69b.zip'
PIN='c0a5b64d12c4fe8396174aa7a34a1f7321b192b877615a631bdaa8584b4eefd8'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r142/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r143').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R142','ContinuoNet R143'),('def round142(','def round143('),
        (' = round142\n',' = round142 = round143\n'),
        ('verified23 = verified142 =','verified23 = verified143 = verified142 ='),("model='R142'","model='R143'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R142'","trace['model']!='R143'")
    edit(st,'untreated R142 reference','untreated R143 reference')
    (p/'r143/interior143.py').write_bytes((D/'interior143.py').read_bytes())
    edit(reader,"                    p=return40.plan(draft,p,packet,respond)","""                    p=return40.plan(draft,p,packet,respond)
                    if florid>0:
                        from r143 import interior143
                        p=interior143.plan(p,packet,respond,allocation['fixed'])""")
    gr=p/'r028/ground28.py'
    edit(gr,'def schedule(base,required):','def schedule(base,required,remember=None):')
    edit(gr,"            held=reserve(r.env,i,required[i],protect)","""            held=reserve(r.env,i,required[i],protect)
            if remember:remember(base,r.env,i,held)""")
    gate=p/'r141/landing141.py'
    edit(gate,'from r142 import sixth142','from r142 import sixth142\nfrom r143 import interior143')
    edit(gate,"or e.score[s.event]['multi'] or e.carry[i] or i in p.kb.cad.starts",
         "or e.score[s.event]['multi'] or (e.carry[i] and not interior143.common(p,i)) or i in p.kb.cad.starts")
    edit(gate,'len(keys-e.enter[i]-e.leave[i])','len(keys-e.enter[i]-e.leave[i]-e.carry[i])')
    edit(p/'r122/speak122.py',"(getattr(s,'arrival',None)=='phrygian'and not landing141.landing(p,i)) or e.carry[i] or s.d<=0):",
         "((getattr(s,'arrival',None)=='phrygian'or e.carry[i])and not landing141.landing(p,i)) or s.d<=0):")
    doc=p/'README.md'
    doc.write_text("# R143 · Remember the exit from a written interior seventh.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'143')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r143/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
