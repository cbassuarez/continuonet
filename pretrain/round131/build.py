"""Build R131 from the pinned R130 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round130/player-c10c6dd5f528.zip'
PIN='7d64b58c24d65242d78e805d067c59e111da7e5885ab97c509face468263d7be'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r130/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r131').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R130','ContinuoNet R131'),('def round130(','def round131('),
        (' = round130\n',' = round130 = round131\n'),
        ('verified23 = verified130 =','verified23 = verified131 = verified130 ='),("model='R130'","model='R131'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R130'","trace['model']!='R131'")
    edit(st,'untreated R130 reference','untreated R131 reference')
    player=p/'r130/lead130.py'
    edit(player,'    plan=postponement(value,move,())',"""    held={slots[1]['voicing'][j] for a,b,_,_,j in value['counterpoint']['required_motion']
          if a==1 and b==2 and j is not None and slots[0]['voicing'][j]==slots[1]['voicing'][j]}
    plan=postponement(value,move,(),held)""")
    edit(player,"if n['kind'] in ('place','spread') and n['m'] in plan:","if n['kind'] in ('place','spread','resolution') and n['m'] in plan:")
    edit(player,'    only_support(base,value,plan)','    only_support(base,value,plan,preparing=True)')
    bridge=p/'r029/join29.py'
    edit(bridge,'def postponement(p,ms,owed):','def postponement(p,ms,owed,held=()):')
    edit(bridge,"        if n['i'] or n['hand']!='R' or n['kind'] not in ('place','spread') or n['m'] in protected:",
         """        preparation=n['kind']=='resolution' and n['m'] in held
        if n['i'] or n['hand']!='R' or n['m'] in protected or (not preparation and n['kind'] not in ('place','spread')):""")
    edit(bridge,"        seq=[(plan[m] if h=='R' and m in free and k in ('place','spread') else a,u,m,h,k,v)",
         """        held=set(e.leave[i]) & set(e.carry[i+1]) if preparing else set()
        seq=[(plan[m] if h=='R' and m in free and
              (k in ('place','spread') or (k=='resolution' and m in held)) else a,u,m,h,k,v)""")
    edit(bridge,'def only_support(p,other,plan):','def only_support(p,other,plan,preparing=False):')
    edit(bridge,"           and n['kind'] in ('place','spread') else n for n in p['actions']]",
         """           and (n['kind'] in ('place','spread') or (preparing and n['kind']=='resolution')) else n for n in p['actions']]""")
    doc=p/'README.md'
    doc.write_text("# R131 · Distinguish preparing a note from resolving it.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'131')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r131/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
