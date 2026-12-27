"""Build R087 from the pinned R086 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round086/player-1c4953804c6f.zip'
PIN='f4185c9acc7fb5d88f1f844fb48eae305c7d2860dac611a0e970ee88e5856385'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r086/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r087').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R086','ContinuoNet R087'),('def round086(','def round087('),
        (' = round086\n',' = round086 = round087\n'),
        ('verified23 = verified86 =','verified23 = verified87 = verified86 ='),("model='R086'","model='R087'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R086'","trace['model']!='R087'")
    edit(st,'untreated R086 reference','untreated R087 reference')
    (p/'r087/contact87.py').write_bytes((D/'contact87.py').read_bytes())
    body=p/'r080/arrival80.py'
    edit(body,"    def prefix(raw):","""    from r087 import contact87
    changes.update(contact87.allow(base,candidate,targets,before[0],after[0]))
    def prefix(raw):""")
    v=p/'voice15.py'
    edit(v,"    for attempt in range(28):","""    blocked87=set()
    for attempt in range(28):""")
    edit(v,"rh_options=dict(opts,deny15=deny,early15=early,order15=order,closing15=closing)",
           "rh_options=dict(opts,deny15=deny,early15=early,order15=order,closing15=closing,blocked87=blocked87)")
    edit(v,"        bounds=p.bounds15","""        from r087 import contact87
        if contact87.retry(p,check['failures'][0],blocked87):
            problems.append(['withdraw_return',check['failures'][0]])
            continue
        bounds=p.bounds15""")
    edit(v,"        super().__init__(*args,**kw)","""        self.blocked87=set(kw.pop('blocked87',()))
        super().__init__(*args,**kw)""")
    edit(p/'voice11.py',"                    release=return86.release(kb,active,m,p,seq)",
          "                    release=key['off'] if i in getattr(self,'blocked87',()) else return86.release(kb,active,m,p,seq)")
    doc=p/'README.md'
    doc.write_text("# R087 · Keep a real release inside a turn and withdraw the turn if the hand fails.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'087')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r087/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
