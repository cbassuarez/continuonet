"""Build R132 from the pinned R131 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round131/player-01b51b0152de.zip'
PIN='c87e4bfcde0e3f575b0840f82b644936ce0650ec244c9d7a143190f78acb51d6'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r131/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r132').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R131','ContinuoNet R132'),('def round131(','def round132('),
        (' = round131\n',' = round131 = round132\n'),
        ('verified23 = verified131 =','verified23 = verified132 = verified131 ='),("model='R131'","model='R132'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R131'","trace['model']!='R132'")
    edit(st,'untreated R131 reference','untreated R132 reference')
    (p/'r132/opening132.py').write_bytes((D/'opening132.py').read_bytes())
    player=p/'r130/lead130.py'
    edit(player,'from types import SimpleNamespace','from types import SimpleNamespace\nfrom r132 import opening132')
    edit(player,'    plan=postponement(value,move,(),held)',"""    heads=opening132.identify(value)
    plan=postponement(value,move,(),held,heads)""")
    edit(player,"        if n['kind'] in ('place','spread','resolution') and n['m'] in plan:",
         """        moving=opening132.head(heads,n['kind'],n['m'],tick)
        if (n['kind'] in ('place','spread','resolution') or moving) and n['m'] in plan:""")
    edit(player,'    session.append((move,option,value,plan,right[0]))',"""    added=bool(plan.keys() & heads.keys())
    session.append(((added,move),option,value,plan,right[0]))""")
    edit(player,"    outcome['lead130']=dict(required=need,placed=sorted(plan.items()),","""    heads=opening132.identify(base)
    moving=sorted(set(heads) & plan.keys())
    if moving:outcome['moving132']=[[m,heads[m],plan[m]]for m in moving]
    outcome['lead130']=dict(required=need,placed=sorted(plan.items()),""")
    bridge=p/'r029/join29.py'
    edit(bridge,'from r130 import lead130','from r130 import lead130\nfrom r132 import opening132')
    edit(bridge,'def postponement(p,ms,owed,held=()):','def postponement(p,ms,owed,held=(),heads=None):')
    edit(bridge,"        if n['i'] or n['hand']!='R' or n['m'] in protected or (not preparation and n['kind'] not in ('place','spread')):",
         """        if n['i'] or n['hand']!='R' or n['m'] in protected:continue
        moving=opening132.head(heads or {},n['kind'],n['m'],round(n['on']*960))
        if not preparation and not moving and n['kind'] not in ('place','spread'):""")
    edit(bridge,'    native=keybed.Bed.commit','    heads=opening132.identify(base) if preparing else {}\n    native=keybed.Bed.commit')
    edit(bridge,"(k in ('place','spread') or (k=='resolution' and m in held)) else a,u,m,h,k,v)",
         """(k in ('place','spread') or (k=='resolution' and m in held) or
               opening132.head(heads,k,m,a)) else a,u,m,h,k,v)""")
    edit(bridge,"    moved=[dict(n,on=plan[n['m']]/960)", "    heads=opening132.identify(p) if preparing else {}\n    moved=[dict(n,on=plan[n['m']]/960)")
    edit(bridge,"or (preparing and n['kind']=='resolution')) else n for n in p['actions']]",
         """or (preparing and n['kind']=='resolution') or
                opening132.head(heads,n['kind'],n['m'],round(n['on']*960))) else n for n in p['actions']]""")
    doc=p/'README.md'
    doc.write_text("# R132 · Give the opening of the moving voice the same room as the hand.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'132')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r132/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
