"""Build R093 from the pinned R092 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round092/player-dbc5a4939f89.zip'
PIN='38ba1d80fbbfdac31a1fe8d620e67580bd3f3e3192477a6af84f50c5bc0bbf03'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r092/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r093').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R092','ContinuoNet R093'),('def round092(','def round093('),
        (' = round092\n',' = round092 = round093\n'),
        ('verified23 = verified92 =','verified23 = verified93 = verified92 ='),("model='R092'","model='R093'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R092'","trace['model']!='R093'")
    edit(st,'untreated R092 reference','untreated R093 reference')
    (p/'r093/spread93.py').write_bytes((D/'spread93.py').read_bytes())
    edit(p/'voice14.py',"""        if selected=='space':
            from r092 import room92
            branch=room92.place(self,i,events,branch)
""","")
    edit(p/'r092/room92.py',"kind in ('spread','place')","kind in ('spread','place','division')")
    edit(p/'voice12.py',"        if accepted:return resolve56.lengthen(self,i,bed,proposal)","""        if accepted:
            from r093 import spread93
            bed,proposal=spread93.settle(self,i,bed,proposal)
            return resolve56.lengthen(self,i,bed,proposal)""")
    edit(p/'voice13.py',"""            seq.append(item)
        row['heard13']=seq""","""            if 'room92'in row:
                from r093 import spread93
                spread93.pace(kb,row,part,item)
            seq.append(item)
        row['heard13']=seq""")
    edit(p/'r034/commit34.py',"""    for row in rows:
        hit=row.get('close07',{})""","""    for row in rows:
        grip=row.get('grip04')or{}
        if grip.get('id') in ('fr-a-207','fr-a-208','it-gas-3','it-gas-4'):
            # A slide or crush is heard against a still-sounding chord.
            # Reserve its mandatory overlap even on a repair many slots later.
            taps=[n for n in grip['proposal']if n[3]=='R']
            last=max(n[0]for n in taps)
            for x,u,m,hand,kind,_ in taps:
                if kind!='grip04':require(x,m,last+1)
        hit=row.get('close07',{})""")
    edit(p/'r034/commit34.py','minimum release ticks already required by MR09.verify.','minimum release ticks required by gesture verification.')
    doc=p/'README.md'
    doc.write_text("# R093 · Use the heard spread for clearance and protect the overlap of an opening slide.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'093')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r093/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
