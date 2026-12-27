"""Build R156 from the pinned R155 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round155/player-824280088175.zip'
PIN='3d1f507e33bd3faa6120929cadddfff7f13e4d7acd0cd96c6c292b52609d0048'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r155/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r156').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R155','ContinuoNet R156'),('def round155(','def round156('),
        (' = round155\n',' = round155 = round156\n'),
        ('verified23 = verified155 =','verified23 = verified156 = verified155 ='),("model='R155'","model='R156'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R155'","trace['model']!='R156'")
    edit(st,'untreated R155 reference','untreated R156 reference')
    (p/'r156/ring156.py').write_bytes((D/'ring156.py').read_bytes())
    m=p/'r155/move155.py'
    edit(m,"from r064 import law64","from r064 import law64\nfrom r156 import ring156")
    edit(m,'def trial():\n    token=_moving.set(True)','def trial(original):\n    token=_moving.set(ring156.obligations(original))')
    edit(m,"        if clear(p,i,notes)and grips04.feasible(p,i,bass+notes):","""        if (clear(p,i,notes) and grips04.feasible(p,i,bass+notes) and
            ring156.safe(_moving.get(),p,i,bass,keys,times,line,seq,notes,contacts,path)):""")
    edit(m,"    z=f['cycle']\n    require(z and all(m==z[i%len(z)]for i,m in enumerate(guide[:-2])),'lost moving guide')",
         "    ring156.prove(f)")
    edit(m,"            edited.update(f['times'][4:-4])","""            paired={t for t,x in f['extra62']}
            edited.update(t for t in f['times'][4:-4]if t not in paired)""")
    f=p/'r054/perform54.py'
    edit(f,"with move155.trial(),flow54.plan(selected,last)", "with move155.trial(result),flow54.plan(selected,last)")
    edit(f,"with move155.trial(),flow54.plan(selected,None)", "with move155.trial(result),flow54.plan(selected,None)")
    doc=p/'README.md'
    doc.write_text("# R156 · Keep the first grip ringing when turning inside the next.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'156')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r156/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
