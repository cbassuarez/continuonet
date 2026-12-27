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
    flow=p/'r054/flow54.py'
    edit(flow,"@contextmanager\ndef plan(flow,ending):",
         """adjusted=ContextVar('committed_lower67',default=None)

@contextmanager
def plan(flow,ending):""")
    edit(flow,"    try:yield\n    finally:intent.reset(token)",
         """    fixed=set()
    saved=adjusted.set(fixed)
    try:yield fixed
    finally:
        adjusted.reset(saved)
        intent.reset(token)""")
    edit(end,'    import poly10,cadence9,grips04',"""    from r028 import ground28
    fixed=ground28.preserve_left(events,i)
    if fixed!=events:
        flow54.adjusted.get().add(i)
        p.log[-1]['fixedLower67']=[(a,b,m)for a,b,m,h,k,v in fixed if h=='L']
    events=fixed
    import poly10,cadence9,grips04""")
    perf=p/'r054/perform54.py'
    edit(perf,"def verify(base,p,flow,ending,request):","def verify(base,p,flow,ending,request,approach=None):")
    edit(perf,"        if not flow:\n            before=keyaudit.decode(reader.verified54(base))",
        """        fixed=v.get('fixedLower67')
        if fixed:
            actual=sorted((t,u,m)for t,u,m,h in ns if t>=a and h!=2)
            require(sorted(map(tuple,fixed))==actual,'changed scheduled bass')
        if not flow or approach is not None:
            source=base if not flow else approach
            before=keyaudit.decode(reader.verified54(source))""")
    edit(perf,"require(prior(base)==prior(p),'earlier fingers changed')",
        "require(prior(source)==prior(p),'earlier fingers changed')")
    edit(perf,"with flow54.plan(flow,last),","with flow54.plan(flow,last) as adjusted,")
    edit(perf,"                        details=verify(base,q,flow,last,request)",
        """                        approach=None
                        v=q['voicelines'][-1]
                        if flow and last and adjusted and v.get('ending54'):
                            # The closing grip can displace an earlier prepared voice.
                            # Compare it against the same roll without the ending.
                            with flow54.plan(flow,None),landing63.plan(base,flow,request):
                                approach=read(*args,**kw)
                            verify(base,approach,flow,None,request)
                        details=verify(base,q,flow,last,request,approach)""")
    edit(perf,"                while attempts:\n                    flow,last=attempts.pop(0)",
        """                supported=None
                while attempts:
                    # Prefer a complete joint plan that needs no adjustment
                    # of the proposed octave. Stay within this same request.
                    if supported and not all(attempts[0]):break
                    flow,last=attempts.pop(0)""")
    edit(perf,"                        result=q\n                        break\n                if explicit or plans:",
        """                        if flow and last and v.get('fixedLower67'):
                            if supported is None:supported=q,details
                            continue
                        supported=None
                        result=q
                        break
                if supported is not None:result,details=supported
                if explicit or plans:""")
    note=p/'README.md'
    note.write_text('# R067 · Keep the bass in the closing grip\n\nOne reader. The ending and keyboard share the same promised lower schedule. All earlier credits apply.\n\n'+note.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'067')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r067/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
