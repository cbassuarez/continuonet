"""Build R126 from the pinned R125 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round125/player-eb0bd310688b.zip'
PIN='316cd37e07740a5821b021206c85b87382c6cddc490accc13b2157672482eacb'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r125/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r126').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R125','ContinuoNet R126'),('def round125(','def round126('),
        (' = round125\n',' = round125 = round126\n'),
        ('verified23 = verified125 =','verified23 = verified126 = verified125 ='),("model='R125'","model='R126'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R125'","trace['model']!='R126'")
    edit(st,'untreated R125 reference','untreated R126 reference')
    for source in ('touch126.py','timing126.py'):
        (p/'r126'/source).write_bytes((D/source).read_bytes())
    e=p/'r121/phrase121.py'
    edit(e,'def earlier(p,i):','def earlier(p,i,cont=None):')
    edit(e,"""    request=passage113._request.get()
    if not request:return
    _,cont=request""","""    if cont is None:
        request=passage113._request.get()
        if not request:return
        _,cont=request""")
    a=p/'r122/speak122.py'
    edit(a,'from random import Random','from r126 import touch126,timing126')
    edit(a,'from keybed import MS\n','')
    edit(a,"state=dict(level=float(amount),fixed=frozenset(),","state=dict(level=float(amount),fixed=frozenset(),continuation=kw.get('continuation')or {},")
    edit(a,"    return min(.25,state['level'])if i in p.omit else state['level']",
            """    f=state['level']
    return min(f,.15+.60*f)if i in p.omit else f""")
    body=a.read_text()
    body=body[:body.index('def rhythm(')]+body[body.index('def plan('):]
    a.write_text(body[:body.index('    rng=Random(')]+"""    groups,answers=touch126.play(p,i,contacts,free,life,amount,_request.get()['continuation'])
    if not groups:return
    return contacts,held,groups,answers


"""+body[body.index('def renew('):])
    edit(a,"""    contacts,held,keep=proposal
    kb=p.kb
    for gestures in (keep,keep[::2],keep[:1]):""","""    contacts,held,groups,answers=proposal
    kb=p.kb
    # Drop complete groups before trying fewer fingers. Re-evaluate the actual
    # pulse when thinning changes a proposed rhythm.
    for count in dict.fromkeys((len(groups),(len(groups)+1)//2,1)):
        original=groups[:count]
        chosen,timing=timing126.place(p,i,contacts,original)
        gestures=[item for group in chosen for item in group]
        answered=[(a,m,n)for a,m,n in answers if any(x==a and y==n for row in original for x,y,_ in row)]""")
    edit(a,'                    lifts=[(t-gap,m)for t,m,gap in gestures])',"""                    lifts=[(t-gap,m)for t,m,gap in gestures],groups=[len(g)for g in chosen],
                    timing=timing,answers=answered)""")
    edit(a,"        if len(gestures)==1:break\n",'')
    doc=p/'README.md'
    doc.write_text("# R126 · Let a chord ring through freely spaced returns of the fingers.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'126')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r126/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
