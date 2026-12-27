"""Build R080 from the pinned R079 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round079/player-9e046a6cf464.zip'
PIN='a898717af1fad897087af1b38d830543dc59c2d437feb57f4e13c0174ec301f9'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r079/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r080').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R079','ContinuoNet R080'),('def round079(','def round080('),
        (' = round079\n',' = round079 = round080\n'),
        ('verified23 = verified79 =','verified23 = verified80 = verified79 ='),("model='R079'","model='R080'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R079'","trace['model']!='R080'")
    edit(st,'untreated R079 reference','untreated R080 reference')
    (p/'r080/arrival80.py').write_bytes((D/'arrival80.py').read_bytes())
    c=p/'cadence9.py'
    edit(c,'            a.phrygian=b.b%12',"""            a.phrygian=b.b%12
            from r080 import arrival80
            if arrival80.REQUIRE.get() and arrival80.approach(a,b):a.depart80=True""")
    edit(c,'    return banned-harmony',"""    if getattr(s,'depart80',False):return (banned-harmony)|{s.b%12}
    return banned-harmony""")
    edit(p/'decisions.py',"    if s.event in octaves:vs=tuple(v for v in vs if v[0]>s.b+12)", """    if s.event in octaves:vs=tuple(v for v in vs if v[0]>s.b+12)
    if getattr(s,'depart80',False):
        vs=tuple(v for v in vs if all(m%12!=s.b%12 for m in v))""")
    v=p/'voice15.py'
    edit(v,'        lead46.prepare(self,i,protect)',"""        lead46.prepare(self,i,protect)
        from r080 import arrival80
        arrival80.revoice(self,i,protect)""")
    edit(v,"            u=self.order15.get((i,n['a'],n['m']))","""            from r080 import arrival80
            u=arrival80.lift(i,n,self.order15.get((i,n['a'],n['m'])))""")
    r=p/'voice11.py'
    edit(r,"        choices,edges,_=e.graph\n        row=kb.cad.land.get(i)", """        from r080 import arrival80
        if arrival80.settled(i):
            self.log[-1]['settled80']=True
            return
        choices,edges,_=e.graph
        row=kb.cad.land.get(i)""")
    edit(r,'        if bind:self.due=(r,ps[-1])',"""        if bind:
            from r080 import arrival80
            turn=arrival80.return_note(self,i,r,f,ps,typ,timing)
            if turn:f,ps,typ,timing=turn
            self.due=(r,ps[-1])""")
    worker=p/'r022/cadence/worker.py'
    edit(worker,"def _install(mode, marked, audit, reference):","def _install(mode, marked, audit, reference, bass=None):")
    edit(worker,"        return play_native(*args, **dict(kwargs,clock33=[int(e['mpb']) for e in reference['trajectory']]))",
         """        if bass is not None:kwargs['bass34']=bass
        return play_native(*args, **dict(kwargs,clock33=[int(e['mpb']) for e in reference['trajectory']]))""")
    edit(worker,"def handle(job, respond, mode='learned', landings=None):","""def handle(job, respond, mode='learned', landings=None):
    from r080 import arrival80
    return arrival80.solve(_read,job,respond,mode,landings)

def _read(job, respond, mode, landings):""")
    edit(worker,"    return dict(selected, r022_cadence=record)", """    if mode=='learned':
        from r080 import arrival80
        selected=arrival80.retry(selected,job,respond,marked,record)
    return dict(selected, r022_cadence=record)""")
    edit(p/'r022/cadence/policy.py',"            check(not any(k%12==a['b']%12 and s<join and z>start for s,z,k in notes),",
         """            check(a['b']%12 in a.get('must',()) or not any(k%12==a['b']%12 and s<join and z>start for s,z,k in notes),""")
    edit(p/'r077/landing77.py',"        if row['family']in ('sixth','retained-seventh'):", """        approach=p['structure'][k-1]
        if row['family']=='sixth' and approach['b']%12 in approach['must']:return
        if row['family']in ('sixth','retained-seventh'):""")
    doc=p/'README.md'
    doc.write_text("# R080 · A free voice over the descending semitone\n\nReserve the rising whole step, protect the earlier hand, and keep a doubled departing bass only when the written intervals call for it or no verified alternative survives.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'080')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r080/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
