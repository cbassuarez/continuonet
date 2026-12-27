"""Build R083 from the pinned R082 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round082/player-cc0b397a54d8.zip'
PIN='c94192005fa7edd8e6c9b8c549f87132d438151681dda800e81a034377aec7a9'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r082/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r083').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R082','ContinuoNet R083'),('def round082(','def round083('),
        (' = round082\n',' = round082 = round083\n'),
        ('verified23 = verified82 =','verified23 = verified83 = verified82 ='),("model='R082'","model='R083'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R082'","trace['model']!='R083'")
    edit(st,'untreated R082 reference','untreated R083 reference')
    (p/'r083/intent83.py').write_bytes((D/'intent83.py').read_bytes())
    edit(p/'r080/arrival80.py',"        state=keep82.remember(rehearsal(proposal,base,rank),base)", """        from r083 import intent83
        state=intent83.prepare(keep82.remember(rehearsal(proposal,base,rank),base),base)""")
    edit(p/'voice15.py',"        self.events15=events","""        self.events15=events
        from r083 import intent83
        if intent83.quiet(i):
            self.log[-1]['quiet83']=True
            return events""")
    edit(p/'voice14.py',"        if cfg is not None and candidates:g=2","""        from r083 import intent83
        g=intent83.entry(i,g)
        if cfg is not None and candidates:g=2""")
    div=p/'voice12.py'
    edit(div,"        gate=self.choose12(i,0,base,context)","""        from r083 import intent83
        gate,preserve=intent83.division(i,cands,self.choose12(i,0,base,context))""")
    edit(div,"        idx=self.choose12(i,1,masses,X)","""        idx=self.choose12(i,1,masses,X)
        if preserve is not None and masses[preserve]>-1.e5:
            idx=preserve
            info['offered83']='diminution'""")
    orn=p/'voice11.py'
    edit(orn,"        if not self.decide(i,0,[0,z],[features(),features(play=1,space=space,accent=s.beat==0,","""        from r083 import intent83
        preserve=intent83.ornament(i,pool)
        if not self.decide(i,0,[0,z],[features(),features(play=1,space=space,accent=s.beat==0,""")
    edit(orn,"            before=cad,after=arriving,recent=recent,crowd=crowd/3)]):return events",
            "            before=cad,after=arriving,recent=recent,crowd=crowd/3)]) and preserve is None:return events")
    edit(orn,"        typ=kinds[self.decide(i,1,base,ctx)]","""        typ=kinds[self.decide(i,1,base,ctx)]
        if preserve is not None:typ=preserve[-1]""")
    edit(orn,"        r,f,ps,bind,x,_,typ=group[self.decide(i,2,base,ctx)]","""        r,f,ps,bind,x,_,typ=group[self.decide(i,2,base,ctx)]
        if preserve is not None:
            r,f,ps,bind,x,_,typ=preserve
            info['offered83']=typ""")
    doc=p/'README.md'
    doc.write_text("# R083 · Keep a playable figure as the rest of the grip changes.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'083')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r083/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
