"""Build R082 from the pinned R081 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round081/player-8ef4356c9813.zip'
PIN='b9d365ec799a49d3bafc9029c4ab1fc690989b1f933fa3bb52c1ddf46f0b53fd'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r081/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r082').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R081','ContinuoNet R082'),('def round081(','def round082('),
        (' = round081\n',' = round081 = round082\n'),
        ('verified23 = verified81 =','verified23 = verified82 = verified81 ='),("model='R081'","model='R082'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R081'","trace['model']!='R082'")
    edit(st,'untreated R081 reference','untreated R082 reference')
    (p/'r082/keep82.py').write_bytes((D/'keep82.py').read_bytes())
    arrival=p/'r080/arrival80.py'
    edit(arrival,"    need(prefix(before)==prefix(after),'prefix')","    need(sorted(prefix(before))==sorted(prefix(after)),'prefix')")
    edit(arrival,"        state=rehearsal(targets,base,rank)","""        from r082 import keep82
        proposal={i:dict(t)for i,t in targets.items()}
        state=keep82.remember(rehearsal(proposal,base,rank),base)""")
    edit(arrival,"            reports=verify(base,other,targets,marked,rank)","            reports=verify(base,other,proposal,marked,rank)")
    edit(arrival,"                    offered=additional,selected=stamp)","                    targets=list(proposal.values()),offered=additional,selected=stamp)")
    voice=p/'voice15.py'
    edit(voice,"        V,E,_=e.graph;kb=self.kb","""        from r080 import arrival80
        if arrival80.settled(i):return
        V,E,_=e.graph;kb=self.kb""")
    edit(voice,"        ns=parts(window)","""        from r082 import keep82
        keep82.preserve(self,i,window,promised,endfixed)
        ns=parts(window)""")
    edit(p/'cadence11.py',"                    a=t+kb.ticks(min(.11*duration,.009+target*.42))","""                    from r082 import keep82
                    a=keep82.octave(i,m,t+kb.ticks(min(.11*duration,.009+target*.42)))""")
    doc=p/'README.md'
    doc.write_text("# R082 · Keep earlier gates, closing octaves and one verified repair log.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'082')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r082/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
