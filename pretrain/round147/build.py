"""Build R147 from the pinned R146 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round146/player-657289360b85.zip'
PIN='12668203a4498beeb3fca99ad7fccc91d9d81d02246d212a7ef6c38e2a2d9f86'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r146/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r147').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R146','ContinuoNet R147'),('def round146(','def round147('),
        (' = round146\n',' = round146 = round147\n'),
        ('verified23 = verified146 =','verified23 = verified147 = verified146 ='),("model='R146'","model='R147'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R146'","trace['model']!='R147'")
    edit(st,'untreated R146 reference','untreated R147 reference')
    (p/'r147/after147.py').write_bytes((D/'after147.py').read_bytes())
    g=p/'r122/speak122.py'
    edit(g,'    free=[m for m in sorted(contacts) if m not in protected',"""    from r147 import after147
    gate=after147.release(p,i,contacts,renew117.levels())
    if gate:protected=protected-{gate[0]}
    free=[m for m in sorted(contacts) if m not in protected""")
    edit(g,"    if not free or (landing141.landing(p,i)and len(free)<2):return","""    if not free or (landing141.landing(p,i)and len(set(free)-e.carry[i])<2):return""")
    touch=p/'r126/touch126.py'
    edit(touch,'    def draw(t,avoid=()):',"""    from r147 import after147
    gate=after147.release(p,i,contacts,life)
    def draw(t,avoid=()):""")
    edit(touch,'            if m in avoid or kb.sec(contacts[m][1]-t)<.24:continue',"""            if not after147.available(gate,m,t-kb.ticks(.132)):continue
            if m in avoid or kb.sec(contacts[m][1]-t)<.24:continue""")
    edit(touch,'    end=None\n    for group in groups:',"""    end=None
    gate=None
    if getattr(p.env,'retained143',None):
        from r147 import after147
        from r117 import renew117
        gate=after147.release(p,i,contacts,renew117.levels())
    for group in groups:""")
    edit(touch,"            if (kb.abs(t)-last[m]<405*MS", """            if gate and not after147.available(gate,m,t-g):return False
            if (kb.abs(t)-last[m]<405*MS""")
    gate=p/'r141/landing141.py'
    edit(gate,"    return (p.kb.sec(min(t-gap for t,m,gap in gestures)-last)>=.45 and","""    if p.env.carry[i]:
        from r147 import after147
        gate=after147.release(p,i,contacts,renew117.levels())
        for t,m,gap in gestures:
            if m in p.env.carry[i]and (not gate or gate[0]!=m or t-gap<gate[1]):return False
    return (p.kb.sec(min(t-gap for t,m,gap in gestures)-last)>=.45 and""")
    edit(g,"                success=True\n                return trial","""                for t,m,gap in gestures:
                    if m in p.env.carry[i]:
                        p.log[-1]['speaking']['after147']=[m,contacts[m][0],t-gap,t]
                        break
                success=True
                return trial""")
    doc=p/'README.md'
    doc.write_text("# R147 · Return a carried key to the hand after its written resolution.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'147')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r147/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
