"""Build R141 from the pinned R140 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round140/player-bf037e4531cf.zip'
PIN='251dce1e72186d74deb2be154ec9df449c8d84793b65d6e50d2d79087cfc49c7'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r140/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r141').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R140','ContinuoNet R141'),('def round140(','def round141('),
        (' = round140\n',' = round140 = round141\n'),
        ('verified23 = verified140 =','verified23 = verified141 = verified140 ='),("model='R140'","model='R141'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R140'","trace['model']!='R141'")
    edit(st,'untreated R140 reference','untreated R141 reference')
    (p/'r141/landing141.py').write_bytes((D/'landing141.py').read_bytes())
    edit(p/'voice15.py','            if (closing or deny) and replay is None:',
         '            if replay is None and (closing or deny or (kb.cad and kb.cad.land)):')
    space=p/'r127/space127.py'
    edit(space,"import substitution15","import substitution15\nfrom r141 import landing141")
    edit(space,"    which=targets(current.right,speak122._request.get(),problems)", """    state=speak122._request.get()
    which=targets(current.right,state,problems)
    later=landing141.slots(current.right,state,which)
    if later:which=later""")
    edit(space,"    env.space127=frozenset(which)","""    env.space127=frozenset(which)
    env.landing141=frozenset(later)""")
    edit(space,"        if not row.get('simplified'):return False","""        if not row.get('simplified')and not landing141.landing(new.right,i):return False""")
    edit(space,"        s['recovered']=True\n        if i+3 not in old.right.closing15:s['remote139']=True","""        if landing141.landing(new.right,i):
            s['landing141']=True
        else:
            s['recovered']=True
            if i+3 not in old.right.closing15:s['remote139']=True""")
    voice=p/'r122/speak122.py'
    edit(voice,"from r127 import space127","from r127 import space127\nfrom r141 import landing141")
    edit(voice,"    return renew117.renew(p,i,events)","""    elif landing141.landing(p,i):
        f=_request.get()['level']
        trial=renew(p,i,events,min(f,.15+.60*f)if i in p.omit else f)
        if trial is not None:return trial
    return renew117.renew(p,i,events)""")
    edit(voice,"    if not free:return","    if not free or (landing141.landing(p,i)and len(free)<2):return")
    edit(voice,"        trial=events.copy()","""        if not landing141.ready(p,i,contacts,gestures):continue
        trial=events.copy()""")
    edit(p/'r126/touch126.py',"    t=p.a+kb.ticks(max(.185,first))","""    from r141 import landing141
    first=landing141.delay(p,i,contacts,first)
    t=p.a+kb.ticks(max(.185,first))""")
    doc=p/'README.md'
    doc.write_text("# R141 · Give long interior arrivals room to sound again.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'141')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r141/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
