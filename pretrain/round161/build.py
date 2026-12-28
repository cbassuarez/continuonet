"""Build R161 from the pinned R160 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round160/player-beb381603186.zip'
PIN='3cc646fb54d16b3b91042a92d210a34a8bb82a6db6a6b106d34664c94805d2c5'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r160/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r161').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R160','ContinuoNet R161'),('def round160(','def round161('),
        (' = round160\n',' = round160 = round161\n'),
        ('verified23 = verified160 =','verified23 = verified161 = verified160 ='),("model='R160'","model='R161'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R160'","trace['model']!='R161'")
    edit(st,'untreated R160 reference','untreated R161 reference')
    (p/'r161/reach161.py').write_bytes((D/'reach161.py').read_bytes())
    h=p/'r160/carry160.py'
    edit(h,'    wants={}',"""    from r161 import reach161
    hand={(r['tick'],r['pitch']):r for r in piece['fingering']['assignments']if r['track']==2}
    wants={}""")
    edit(h,'        if edits:wants[i]=edits',"""        edits=reach161.select(f,edits,hand)
        if edits:wants[i]=edits""")
    edit(h,'    if edits!=wants[i]:return notes',"""    if any(value not in edits for value in wants[i]):return notes
    edits=wants[i]""")
    edit(h,"    require(marks==list(openings(f,ends,mpb,start,stop)),'unplanned sounding turn')",
      """    allowed=list(openings(f,ends,mpb,start,stop))
    require(marks==[r for r in allowed if r in marks],'unplanned sounding turn')""")
    edit(h,'    old=move155.parts(before)',"""    wanted=wishes(before)
    old=move155.parts(before)""")
    edit(h,"        for j,u,b in f.get('ring160',[]):", """        if 'ring160'in f:require(f['ring160']==wanted.get(i),'unprepared reach')
        for j,u,b in f.get('ring160',[]):""")
    edit(h,"            return a,m,u,r['hand'],r['track'],r['finger']",
            """            return (a,m,r['track']),dict(r,end=u)""")
    doc=p/'README.md'
    doc.write_text("# R161 · Keep the same fingers while a grip gathers.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'161')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r161/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
