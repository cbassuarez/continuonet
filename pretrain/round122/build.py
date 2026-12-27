"""Build R122 from the pinned R121 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round121/player-d8327f4b307e.zip'
PIN='85f9a952731a822b05cb3b0ca2c858b0bfcf0fc9171405ceadebe8a01ff73f21'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r121/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r122').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R121','ContinuoNet R122'),('def round121(','def round122('),
        (' = round121\n',' = round121 = round122\n'),
        ('verified23 = verified121 =','verified23 = verified122 = verified121 ='),("model='R121'","model='R122'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R121'","trace['model']!='R122'")
    edit(st,'untreated R121 reference','untreated R122 reference')
    (p/'r122/speak122.py').write_bytes((D/'speak122.py').read_bytes())
    edit(reader,'from r119 import dance119','from r119 import dance119\nfrom r122 import speak122')
    edit(reader,'@dance119.invite','@speak122.invite\n@dance119.invite')
    edit(reader,"    request = {'mode':'cadence'","    speak122.respect(allocation)\n    request = {'mode':'cadence'")
    voice=p/'voice15.py'
    edit(voice,'        self.order15=order15 or {};self.deny15=set(deny15);self.early15=set(early15);self.tempo15=[]',
         """        from r122 import speak122
        deny15,early15=speak122.reconsider(self.env,deny15,early15,closing15)
        self.order15=order15 or {};self.deny15=set(deny15);self.early15=set(early15);self.tempo15=[]""")
    edit(voice,"""        if passage113.space_for_hand(self,i,line,probe):line=[]
        for trial in range(3):""","""        if passage113.space_for_hand(self,i,line,probe):line=[]
        from r122 import speak122
        self.window122=speak122.window(self,i,probe)
        selected=i not in self.omit
        if self.window122 is not None:
            line=[];mode='hold';rare=False
            self.omit.add(i)
        for trial in range(3):""")
    edit(voice,"        if getattr(self,'reading21',False):self.check_landings(i)","""        if self.window122 is not None and selected and not self.log[-1].get('simplified'):
            self.omit.discard(i)
        self.window122=None
        if getattr(self,'reading21',False):self.check_landings(i)""")
    edit(p/'play.py',"""            from r117 import renew117
            chosen=renew117.renew(kb.right,i,chosen)""","""            from r122 import speak122
            chosen=speak122.before(kb.right,i,chosen)""")
    edit(p/'r121/phrase121.py','s.d<max(3,e.meter)','s.d<max(6,2*e.meter)')
    doc=p/'README.md'
    doc.write_text("# R122 · Keep a grip speaking while its free fingers move.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'122')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r122/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
