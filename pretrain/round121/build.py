"""Build R121 from the pinned R120 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round120/player-4f134d4cd3f6.zip'
PIN='196c2b323cff88bf7f117bcb292a90c2944f787c26687ac3bd65b87a8f84f9cc'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r120/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r121').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R120','ContinuoNet R121'),('def round120(','def round121('),
        (' = round120\n',' = round120 = round121\n'),
        ('verified23 = verified120 =','verified23 = verified121 = verified120 ='),("model='R120'","model='R121'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R120'","trace['model']!='R121'")
    edit(st,'untreated R120 reference','untreated R121 reference')
    (p/'r121/phrase121.py').write_bytes((D/'phrase121.py').read_bytes())
    # Preserve the original allocation and cadence retry. Movement must earn a place inside its phrase.
    edit(reader,'from r120 import open120\n','')
    edit(reader,'open120.promote(allocate,text,bass,config,','allocate(text,bass,config,')
    edit(p/'voice15.py',"""        from r120 import open120
        deny15,early15=open120.retry(self.env,deny15,early15,closing15)
""",'')
    ticket=p/'r120/open120.py'
    core,tail=ticket.read_text().split('\n\ndef promote(')
    assert 'def retry('in tail and core.endswith('            return proposed\n')
    ticket.write_text(core)
    edit(ticket,'from math import isfinite\n','')
    edit(ticket,'import decisions','from r121 import phrase121')
    edit(ticket,'    # Candidate selection sees only committed motion on earlier notes.',
         '    if not phrase121.moving(p,i,amount):return')
    edit(ticket,'        level=.16+.53*amount','        level=.12+.29*amount')
    edit(ticket,'        target=min(74,available-1,','        target=min(23,available-1,')
    edit(ticket,'    scored=[(merit(c),c) for c in viable]','    scored=phrase121.score(p,i,[(merit(c),c) for c in viable])')
    edit(ticket,"            p.log[-1].pop('rejection',None)","""            row=p.log[-1]
            if 'answer121'in row and row['answer121']['proposed']!=list(c['keys']):
                row['answer121']['withdrawn']='other candidate accepted'
            row.pop('rejection',None)""")
    edit(ticket,'            return proposed\n',"""            return proposed
    p.log[-1].pop('answer121',None)
""")
    edit(p/'r110/divide110.py','        if pick!=idx:',"""        from r121 import phrase121
        if pick==idx and phrase121.try_answer(p,i,idx,cands,events):return True
        if pick!=idx:""")
    doc=p/'README.md'
    doc.write_text("# R121 · Return to the same place by another division.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'121')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r121/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
