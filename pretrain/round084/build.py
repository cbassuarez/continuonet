"""Build R084 from the pinned R083 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round083/player-021286c44cb5.zip'
PIN='77b33adc5e7e8e8745a468313d5cbc0beb9789fa206420cad0b983e672c62a8c'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r083/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r084').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R083','ContinuoNet R084'),('def round083(','def round084('),
        (' = round083\n',' = round083 = round084\n'),
        ('verified23 = verified83 =','verified23 = verified84 = verified83 ='),("model='R083'","model='R084'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R083'","trace['model']!='R084'")
    edit(st,'untreated R083 reference','untreated R084 reference')
    (p/'r084/contour84.py').write_bytes((D/'contour84.py').read_bytes())
    ins=p/'r083/intent83.py'
    edit(ins,"            if not keys or any(m%12==t['low']%12 for m in (keys[:-1]if bind else keys)):continue","            if not keys:continue")
    edit(ins,"('trill','diminution','neighbor','line','turn','flourish')","('trill','diminution','upper','lower','line','turn','flourish')")
    edit(ins,"def division(i,candidates,gate):\n    q=prior(i)\n    if not q or q['kind']=='quiet':return gate,None\n    if q['kind']!='diminution':return 0,None\n    matching=[(tuple(c['attack'])!=q['nominal'],j)for j,c in enumerate(candidates)\n              if c['rank']==q['rank'] and bool(c['bind'])==q['bind']and tuple(c['keys'])==q['keys']\n              and tuple(c['source']['steps'])==q['steps']]\n    return (1,min(matching)[1])if matching else (gate,None)\n\ndef ornament(i,pool):\n    q=prior(i)\n    if q and q['kind']not in ('quiet','diminution'):\n        for c in pool:\n            rank,shape,keys,bind,_,_,kind=c\n            if (kind==q['kind']and rank==q['rank']and bool(bind)==q['bind']and\n                    tuple(shape['steps'])==q['steps']and tuple(keys)==q['keys']):return c","""def division(i,candidates,gate):
    from r084 import contour84
    return contour84.division(prior(i),candidates,gate)

def ornament(i,pool):
    from r084 import contour84
    return contour84.ornament(prior(i),pool)""")
    doc=p/'README.md'
    doc.write_text("# R084 · Move a figure by its scale steps when its original position is occupied.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'084')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r084/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
