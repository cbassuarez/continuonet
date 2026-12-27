"""Build R111 from the pinned R110 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round110/player-c2590e2b829f.zip'
PIN='5def8f5939b0e61bf5c31a8ae4810c7db932575fd8bf09d7775766f9b4aaddaa'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r110/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r111').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R110','ContinuoNet R111'),('def round110(','def round111('),
        (' = round110\n',' = round110 = round111\n'),
        ('verified23 = verified110 =','verified23 = verified111 = verified110 ='),("model='R110'","model='R111'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R110'","trace['model']!='R111'")
    edit(st,'untreated R110 reference','untreated R111 reference')
    for name in ('contact111','reuse111'):
        (p/'r111'/(name+'.py')).write_bytes((D/(name+'.py')).read_bytes())
    fingers=p/'fingers15.py'
    def replace(path,label,start,end,change):
        body=path.read_text()
        a=body.index(start,body.index(label))
        b=body.index(end,a+len(start))
        edit(path,body[a:b],change)
    replace(fingers,'def verify(','    time=keyaudit.clock(tempo)','def releases(',
"""    from r111 import contact111
    return contact111.verify([(*r,j)for j,r in enumerate(rows)],keyaudit.clock(tempo),1000*ppq)

""")
    edit(fingers,'    time=keyaudit.clock(tempo)\n    notes=sorted(tuple(map(int,z)) for z in notes)',"""    from r111 import reuse111
    tempo=tuple(map(tuple,tempo))
    time=keyaudit.clock(tempo)
    notes=sorted(tuple(map(int,z)) for z in notes)""")
    edit(fingers,'        rows,error=_hand(hand,part,time,1000*int(ppq))',"""        if len(part)>192:
            rows,error=_hand(hand,part,time,1000*int(ppq))
        else:
            rows,error=reuse111.witness(hand,part,tempo,ppq)""")
    edit(fingers,'def releases(notes,tempo,ppq,protected=frozenset(),cut=0,minimum=None):',
"""def releases(notes,tempo,ppq,protected=frozenset(),cut=0,minimum=None):
    from r111 import reuse111
    rows=tuple(tuple(r)for r in notes)
    if len(rows)>192:return compute_releases(rows,tempo,ppq,protected,cut,minimum)
    out=reuse111.releases(rows,tuple(map(tuple,tempo)),ppq,frozenset(protected),
            cut,frozenset((minimum or {}).items()))
    return list(out) if out is not None else None

def compute_releases(notes,tempo,ppq,protected,cut,minimum):""")
    sub=p/'substitution15.py'
    edit(sub,'    contacts=[];busy=[]','    from r111 import contact111\n    contacts=[];busy=[]')
    edit(sub,'        if not base.verify([n],tempo,ppq,[r]):return False',
            "        if not contact111.single(*n,r['finger'],r['hand']):return False")
    replace(sub,'def verify(','    live=[]','def test():',
"""    events=sorted((*n,r['finger'],r['hand'],i)for n,i,r in contacts)
    return contact111.verify(events,time,unit)

""")
    voice=p/'voice12.py'
    replace(voice,'def candidate_set(','                    dur=width/s.d*span','                    if (attack,ps) in seen:',
"""                    from r111 import reuse111
                    raw,relative=reuse111.timing(ps,bound,tuple(f['on']),tuple(f['source']['written_ticks']),
                            width,span,s.d,tempo,tuple(s.pcs),kb.mpb)
                    if raw[1]-kb.sec(a-t)<.085:continue
                    on=list(raw)
                    attack=tuple(t+x for x in relative)
""")
    edit(voice,'        def forecast(history):',"""        previous_predictions={}
        def forecast(history):
            key=tuple(history)
            if key in previous_predictions:return previous_predictions[key]""")
    edit(voice,'            return meter12.soft(shape56.logits(L,history,mode_depth,z))',
"""            result=meter12.soft(shape56.logits(L,history,mode_depth,z))
            previous_predictions[key]=result
            return result""")
    doc=p/'README.md'
    doc.write_text("# R111 · Share the conductor for simultaneous substitutions and reuse bounded immutable finger and rhythm calculations.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'111')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r111/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
