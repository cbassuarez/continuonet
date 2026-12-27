"""Build R144 from the pinned R143 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round143/player-00383ebaef1c.zip'
PIN='f23cff9a8b9f664cf73696f2d0ce61e19061e3e9ec83d0fe5991a28ed726b797'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r143/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r144').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R143','ContinuoNet R144'),('def round143(','def round144('),
        (' = round143\n',' = round143 = round144\n'),
        ('verified23 = verified143 =','verified23 = verified144 = verified143 ='),("model='R143'","model='R144'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R143'","trace['model']!='R144'")
    edit(st,'untreated R143 reference','untreated R144 reference')
    (p/'r144/entire144.py').write_bytes((D/'entire144.py').read_bytes())
    g=p/'r143/interior143.py'
    edit(g,'def target(base,fixed):',"""def target(base,fixed):
    trace=base.get('round022') or base['round024']""")
    edit(g,"base['round022'].keys()", "trace.keys()")
    edit(g,"base['round022']['details'].get('approaches')", "trace['details'].get('approaches')")
    edit(g,"    i,row=options[0]","""    i,row=options[0]
    from r144 import entire144
    if not entire144.selected(i):return base""")
    edit(reader,'@notation73.shared',"""from r144 import entire144

@notation73.shared
@entire144.rehearse""")
    edit(p/'play.py','        stops[m]=min(d,round(d*gate))',"""        stops[m]=min(d,round(d*gate))
        if getattr(env,'retained143',None)and not probe:
            from r144 import entire144
            entire144.release(kb.right,i,m,stops)""")
    doc=p/'README.md'
    doc.write_text("# R144 · Rehearse and compare the whole passage before accepting the seventh.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'144')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r144/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
