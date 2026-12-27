"""Build R151 from the pinned R150 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round150/player-bcde950b9bb6.zip'
PIN='838749838da9767edba5307194d1df215bd0400d649dd1b2953f417c115ef9bd'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r150/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r151').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R150','ContinuoNet R151'),('def round150(','def round151('),
        (' = round150\n',' = round150 = round151\n'),
        ('verified23 = verified150 =','verified23 = verified151 = verified150 ='),("model='R150'","model='R151'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R150'","trace['model']!='R151'")
    edit(st,'untreated R150 reference','untreated R151 reference')
    (p/'r151/answer151.py').write_bytes((D/'answer151.py').read_bytes())
    site=p/'r141/landing141.py'
    edit(site,"from r143 import interior143","from r143 import interior143\nfrom r151 import answer151")
    edit(site,"or row.get('prior')or row.get('speaking')","or row.get('speaking')")
    edit(site,"        if keys!=set(e.path[i])or len(held)!=len(keys)or len(keys-e.enter[i]-e.leave[i]-e.carry[i])<2:continue","""        if keys!=set(e.path[i])or len(held)!=len(keys):continue
        if row.get('prior'):
            if not answer151.bound(p,i,held,left,right):continue
        elif len(keys-e.enter[i]-e.leave[i]-e.carry[i])<2:continue""")
    edit(p/'r147/after147.py',"""at is not None or a<tick(e.sl[i-1].t)or a>=p.a""","""at is not None or a>=p.a""")
    edit(p/'r122/speak122.py',"""    if not free or (landing141.landing(p,i)and len(set(free)-e.carry[i])<2):return""","""    if not free:return
    if landing141.landing(p,i)and len(set(free)-e.carry[i])<2:
        from r151 import answer151
        if not answer151.possible(p,i,contacts,free,gate):return""")
    doc=p/'README.md'
    doc.write_text("# R151 · Preserve the bound resolution and return a free finger after the tie.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'151')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r151/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
