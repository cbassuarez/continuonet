"""Build R140 from the pinned R139 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round139/player-3fed71a32e87.zip'
PIN='dfe22b043463453d7393745dc387f773ae9f340e4bd201327ed39167de3a2680'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r139/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r140').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R139','ContinuoNet R140'),('def round139(','def round140('),
        (' = round139\n',' = round139 = round140\n'),
        ('verified23 = verified139 =','verified23 = verified140 = verified139 ='),("model='R139'","model='R140'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R139'","trace['model']!='R140'")
    edit(st,'untreated R139 reference','untreated R140 reference')
    space=p/'r127/space127.py'
    edit(space,"    env.events128=current.events128","""    env.events128=current.events128
    # Only the decision following a newly reopened host can use this memory.
    # Use its provisional continuation, before any later revoicing.
    hand=current.right
    env.pairs140={}
    for i in which:
        if i+3 in hand.closing15:continue
        pos=i+1
        row=hand.log[pos]
        if row.get('continuation') and row.get('previous_grip'):
            env.pairs140[pos]=(hand.env.path[pos],row['continuation'])""")
    voice=p/'voice11.py'
    edit(voice,'        for j in possible[np.argsort(-draw[possible])]:',"""        order=possible[np.argsort(-draw[possible])]
        pair=getattr(e,'pairs140',{}).get(i)
        if pair:
            order=sorted(order,key=lambda j:choices[i][j]!=pair[0])
        for j in order:""")
    edit(voice,'            for h in np.argsort(-mass[j]):',"""            ranked=np.argsort(-mass[j])
            if pair and q==pair[0]:
                ranked=sorted(ranked,key=lambda h:not (mass[j,h]>0 and choices[i+1][h]==pair[1]))
            for h in ranked:""")
    edit(voice,'                self.log[-1].update(previous_grip=old,continuation=g)',"""                if pair==(q,g):self.log[-1]['recalled140']=True
                self.log[-1].update(previous_grip=old,continuation=g)""")
    doc=p/'README.md'
    doc.write_text("# R140 · Recall a legal next grip in the retake trial.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'140')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r140/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
