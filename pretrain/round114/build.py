"""Build R114 from the pinned R113 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round113/player-7d93ff1da2cf.zip'
PIN='53959b07cbe5288795eb54b0e5fd382bb375aa41fc8f6503e6f3d2a83a087f7c'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r113/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r114').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R113','ContinuoNet R114'),('def round113(','def round114('),
        (' = round113\n',' = round113 = round114\n'),
        ('verified23 = verified113 =','verified23 = verified114 = verified113 ='),("model='R113'","model='R114'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R113'","trace['model']!='R114'")
    edit(st,'untreated R113 reference','untreated R114 reference')
    for k in ('approach114','exchange114'):
        (p/'r114'/(k+'.py')).write_bytes((D/(k+'.py')).read_bytes())
    edit(p/'voice15.py','        lead46.prepare(self,i,protect)',"""        lead46.prepare(self,i,protect)
        from r114 import approach114
        approach114.prepare(self,i,protect)""")
    edit(p/'r029/join29.py',"""    rows=[dict(n,end=min(n['end'],cut)) for n in rendered(p,raw,projection)
          if not keep or time(cut)-time(n['tick'])>10*MS]""","""    original=list(rendered(p,raw,projection))
    rows=[dict(n,end=min(n['end'],cut)) for n in original
          if not keep or time(cut)-time(n['tick'])>10*MS]
    if keep:
        from r114 import exchange114
        exchange114.retain(original,rows,cut,time,MS,tempo)""")
    edit(p/'substitution15.py','        if cuts.get(i)!=(x,y) or any(x<q and u<y for u,q in busy):return False',"""        if 'source114' in change:
            from r114 import exchange114
            if not exchange114.matches(n,change,ordered,time,unit,tempo):return False
        elif cuts.get(i)!=(x,y):return False
        if any(x<q and u<y for u,q in busy):return False""")
    doc=p/'README.md'
    doc.write_text("# R114 · Protect a planned leading voice and the actual time of an earlier finger exchange across a cut.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'114')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r114/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
