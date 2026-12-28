"""Build R165 from the pinned R164 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round164/player-11a1087391e4.zip'
PIN='379f684d3f92ffef07d813b22344c4d4b74a1c66fc8c0d5ee87fec0c8f1d74dd'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r164/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r165').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R164','ContinuoNet R165'),('def round164(','def round165('),
        (' = round164\n',' = round164 = round165\n'),
        ('verified23 = verified164 =','verified23 = verified165 = verified164 ='),("model='R164'","model='R165'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R164'","trace['model']!='R165'")
    edit(st,'untreated R164 reference','untreated R165 reference')
    (p/'r165/heard165.py').write_bytes((D/'heard165.py').read_bytes())
    g=p/'r164/stroke164.py'
    edit(g,"    fresh=sorted(f['extra62']+extra)","    fresh=sorted(f['extra62']+extra,key=lambda z:z[0])")
    edit(g,"    after=sorted([z for z in notes if not lo<=z[0]<=hi]+strokes)",
    """    from r165 import heard165
    choices=heard165.forecasts(seed,event,edited,j)if n==9 else []
    if choices is None:return
    edited['ring66']=heard165.scatter(f['ring66'],j,n)
    edited['reply164'].update(history=choices,spreads=f['ring66'])
    after=sorted([z for z in notes if not lo<=z[0]<=hi]+strokes)""")
    edit(g,"    del old['reply164']","    old['ring66']=mark['spreads']\n    del old['reply164']")
    h=p/'r164/answer164.py'
    edit(h,"    earlier=plan69.choice.set(dict(plan69.choice.get(),bassClock=clock))",
         "    from r165 import heard165\n    earlier=plan69.choice.set(heard165.rehearsal(p,clock))")
    edit(h,"    if p['round024']['florid']<=0:return",
         """    if p['round024']['florid']<=0 or roll['count']<2:return
    if any(v.get('meet69')for v in p['voicelines']):return""")
    edit(h,"    yield {first[3]:first[4]}",
         """    yield {first[3]:first[4]}
    alternative=[x for x in usable if x[3]!=first[3]or abs(x[4][0]-first[4][0])>=3]
    if alternative:
        other=max(alternative)
        yield {other[3]:other[4]}""")
    q=p/'r069/plan69.py'
    edit(q,"        p=read(*args,**kw)\n        taken={}",
         """        p=read(*args,**kw)
        if choice.get().get('confirmed165'):return p
        taken={}""")
    doc=p/'README.md'
    doc.write_text("# R165 · Remember a gathered chord for the next group.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'165')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r165/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
