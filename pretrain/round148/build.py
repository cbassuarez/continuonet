"""Build R148 from the pinned R147 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round147/player-827270ea57d3.zip'
PIN='239655792fe60e83418495b5f6aff5053c35dec6ddbd73018689deb6c8f8fcaa'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r147/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r148').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R147','ContinuoNet R148'),('def round147(','def round148('),
        (' = round147\n',' = round147 = round148\n'),
        ('verified23 = verified147 =','verified23 = verified148 = verified147 ='),("model='R147'","model='R148'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R147'","trace['model']!='R148'")
    edit(st,'untreated R147 reference','untreated R148 reference')
    guard=p/'r147/after147.py'
    edit(guard,'from keybed import MS,tick',"""from keybed import MS,tick
from contextvars import ContextVar
from contextlib import contextmanager

_choice=ContextVar('return148',default=None)

@contextmanager
def deciding():
    state=dict(offered=False,protect=False)
    token=_choice.set(state)
    try:yield state
    finally:_choice.reset(token)

def protect():
    state=_choice.get()
    return state and state['protect']

def offered():
    state=_choice.get()
    if state is not None:state['offered']=True
""")
    edit(guard,"    if not landing141.landing(p,i):return","    if not landing141.landing(p,i)or protect():return")
    edit(p/'r122/speak122.py',"    life=renew117.levels()\n    groups,answers=touch126.play","""    if gate and gate[0]in free:after147.offered()
    life=renew117.levels()
    groups,answers=touch126.play""")
    outer=p/'r144/entire144.py'
    edit(outer,"""            trial=read(*args,**kw)
            return check(first,trial,i)""","""            from r147 import after147
            with after147.deciding() as choice:
                try:
                    trial=read(*args,**kw)
                    return check(first,trial,i)
                except (ValueError,AssertionError):
                    if not choice['offered']:raise
                # This is the original protected proposal, with its own
                # verified contacts, on the same seed and same instrument.
                choice['protect']=True
                return check(first,read(*args,**kw),i)""")
    edit(reader,"                    if florid>0:", "                    if florid>0 and entire144.active():")
    edit(outer,'def selected(i):',"""def active():
    return _focus.get()is not None

def selected(i):""")
    doc=p/'README.md'
    doc.write_text("# R148 · Hold the seventh if the following return cannot be proved.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'148')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r148/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
