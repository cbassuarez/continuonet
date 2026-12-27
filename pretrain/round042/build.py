"""Register one recurrent head and verified replay inside the ordinary reader."""
from pathlib import Path
from hashlib import sha256
import sys,json,shutil,zipfile
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE.parent))
from round025.build import edit,hashes,seal
PIN='363939e17388e1240a1f0259dd7a4b97d9613a18022becb326f0eeeb5b0f1dd3'
PARENT=ROOT/'local/round041/player-724c04d7e33e.zip'
WORK=ROOT/'local/round042'

def stage(player):
    if sha256(PARENT.read_bytes()).hexdigest()!=PIN:raise ValueError('Unrecognized R041')
    with zipfile.ZipFile(PARENT) as z:
        files=json.loads(z.read('r041/manifest.json'))['files']
        z.extractall(player,sorted(files))
    if hashes(player)!=files:raise ValueError('Parent failed verification')
    folder=player/'r042'
    folder.mkdir()
    shutil.copyfile(HERE/'memory42.py',folder/'memory42.py')
    reader=player/'reader.py'
    edit(reader,'ContinuoNet R041','ContinuoNet R042')
    edit(reader,'def round041(','def round042(')
    edit(reader,'round040 = round041','round040 = round041 = round042')
    edit(reader,'verified41 = verified40','verified42 = verified41 = verified40')
    edit(reader,"model='R041'","model='R042'")
    edit(reader,'from r030 import measured30','from r030 import measured30\nfrom r042 import memory42')
    edit(reader,'@measured30.carry(_LOCK)','@memory42.ordinary(_LOCK)\n@measured30.carry(_LOCK)')
    stroke=player/'r024/strokes/strokes24.py'
    edit(stroke,"trace['model']!='R041'","trace['model']!='R042'")
    edit(stroke,'untreated R041 reference','untreated R042 reference')
    play=player/'play.py'
    edit(play,"            events.append((t,stop,m,'L',kind,True))",
         """            from r042 import memory42
            events.append((t,memory42.bass_end(k,m,stop),m,'L',kind,True))""")
    edit(play,"        donor=example(y,x,uniforms[k])",
         """        from r042 import memory42
        protected42=memory42.anchor(k)
        if protected42:y=protected42[0]
        donor=example(y,x,uniforms[k])""")
    edit(play,"        erng=np.random.default_rng(execution[k])",
         """        if protected42:mode=protected42[1]
        erng=np.random.default_rng(execution[k])""")
    voice=player/'voice14.py'
    edit(voice,'''        prob=soft(logits);rng=np.random.default_rng([self.random14,i,14000+head])
        k=int(np.argmax(logits+rng.gumbel(size=len(base))))''',
        '''        rng=np.random.default_rng([self.random14,i,14000+head])
        noise=rng.gumbel(size=len(base))
        if head==1 and len(base)==3:
            from r042 import memory42
            logits=memory42.gate(self,i,logits,noise)
        prob=soft(logits)
        k=int(np.argmax(logits+noise))''')

if __name__=='__main__':print(seal(stage,WORK,PIN,'042'))
