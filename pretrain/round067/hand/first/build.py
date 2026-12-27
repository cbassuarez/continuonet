"""Build the single R067 reader from the sealed R066 parent and committed bass schedule."""
from pathlib import Path
from hashlib import sha256
import sys,shutil,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round066/player-235f8b7249cd.zip'
PIN='666ba454f0bf597f986d79276a7769262da07754f024e2d58f32826c3cb1b0c7'
def pinned(f,h):
    b=f.read_bytes()
    assert sha256(b).hexdigest()==h
    return b

def stage(p):
    pinned(BASE,PIN)
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r066/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    dest=p/'r067'
    dest.mkdir()
    reader=p/'reader.py'
    for a,b in [('ContinuoNet R066','ContinuoNet R067'),('def round066(','def round067('),
        ('round065 = round066','round065 = round066 = round067'),
        ('verified66 = verified65','verified67 = verified66 = verified65'),("model='R066'","model='R067'")]:
        edit(reader,a,b)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R066'","trace['model']!='R067'")
    edit(st,'untreated R066 reference','untreated R067 reference')
    ground=p/'r028/ground28.py'
    edit(ground,"from unittest.mock import patch","from unittest.mock import patch\nimport sys")
    edit(ground,'def written(p, marks):',"""def preserve_left(events,i):
    # With no earlier promise there is nothing to project.
    return events


def written(p, marks):""")
    edit(ground,"    def previous(bed,events,i,end):","    def lower(events,i):")
    edit(ground,"        events=[(*prior(a,u,m,h,k),m,h,k,v) for a,u,m,h,k,v in events]\n        return commit(bed,events,i,end)",
        """        return [(*prior(a,u,m,h,k),m,h,k,v) for a,u,m,h,k,v in events]

    def previous(bed,events,i,end):
        return commit(bed,lower(events,i),i,end)""")
    edit(ground,"        with patch.object(keybed.Bed,'commit',previous),patch.object(voice15.Player,'finger',lifts):",
        """        with patch.object(keybed.Bed,'commit',previous),patch.object(voice15.Player,'finger',lifts),patch.object(sys.modules[__name__],'preserve_left',lower):""")
    end=p/'r054/ending54.py'
    edit(end,'    import poly10,cadence9,grips04',"""    from r028 import ground28
    events=ground28.preserve_left(events,i)
    import poly10,cadence9,grips04""")
    note=p/'README.md'
    note.write_text('# R067 · Keep the bass in the closing grip\n\nOne reader. The ending and keyboard share the same promised lower schedule. All earlier credits apply.\n\n'+note.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'067')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r067/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
