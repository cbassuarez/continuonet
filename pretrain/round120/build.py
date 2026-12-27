"""Build R120 from the pinned R119 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round119/player-a95df50c5662.zip'
PIN='12924cb5a5ac4f5cd04de88c2c2d2c4d8c8de9bcdb3d664962adf81422772ef2'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r119/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r120').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R119','ContinuoNet R120'),('def round119(','def round120('),
        (' = round119\n',' = round119 = round120\n'),
        ('verified23 = verified119 =','verified23 = verified120 = verified119 ='),("model='R119'","model='R120'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R119'","trace['model']!='R120'")
    edit(st,'untreated R119 reference','untreated R120 reference')
    for name in ('open120.py','passaggio_model.json','cell_timing.json'):
        file=D/name
        if name.endswith('.json'):
            report=json.loads((D/name.replace('_model','').replace('.json','_report.json')).read_bytes())
            assert sha256(file.read_bytes()).hexdigest()==report['fit'if 'model'in name else'weights']
        (p/'r120'/name).write_bytes(file.read_bytes())
    edit(reader,'from r023.placement import allocate',
         'from r023.placement import allocate\nfrom r120 import open120')
    edit(reader,'omit, allocation = allocate(text,bass,config,','omit, allocation = open120.promote(allocate,text,bass,config,')
    edit(p/'voice12.py','def candidate_set(self,i,actions):','def candidate_set(self,i,actions,source_fn=None):')
    edit(p/'voice12.py',"source=getattr(self,'patterns',patterns)(", "source=(source_fn or getattr(self,'patterns',patterns))(")
    edit(p/'voice15.py',"        self.order15=order15 or {};self.deny15=set(deny15);self.early15=set(early15);self.tempo15=[]",
         """        from r120 import open120
        deny15,early15=open120.retry(self.env,deny15,early15,closing15)
        self.order15=order15 or {};self.deny15=set(deny15);self.early15=set(early15);self.tempo15=[]""")
    edit(p/'voice15.py',"""        if i in self.omit:return events
        return super().arrange(i,events,quiet,mode)""",
         """        if i in self.omit:return events
        from r120 import open120
        offered=open120.offer(self,i,events,quiet)
        return offered if offered is not None else super().arrange(i,events,quiet,mode)""")
    doc=p/'README.md'
    doc.write_text("# R120 · Let a voice move through the length of a long bass.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'120')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r120/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
