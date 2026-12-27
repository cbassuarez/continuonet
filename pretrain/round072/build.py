"""Carry old pulses beyond the life of the physical contact solver."""
from pathlib import Path
from hashlib import sha256
import sys,shutil,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round071/player-5a14bf833039.zip'
PIN='3edb8b264c4a663657733b32da9e7f7f959fbb82542329c783d7f700c4d9fc11'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r071/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    dest=p/'r072'
    dest.mkdir()
    shutil.copyfile(D/'traces72.py',dest/'traces72.py')
    reader=p/'reader.py'
    for a,b in [('ContinuoNet R071','ContinuoNet R072'),('def round071(','def round072('),
        ('round069 = round071','round069 = round071 = round072'),
        ('verified71 = verified69','verified72 = verified71 = verified69'),("model='R071'","model='R072'")]:
        edit(reader,a,b)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R071'","trace['model']!='R072'")
    edit(st,'untreated R071 reference','untreated R072 reference')
    m=p/'r071/motif70.py'
    src=m.read_text()
    edit(m,src[src.index('def prefix('):src.index('def phrase(')],'''def prefix(after):
    from r072 import traces72
    return traces72.prefix(after)

''')
    edit(p/'r030/measured30.py',"        x=list(row['x'])","""        from r072 import traces72
        traces72.written(row['written'])
        x=list(row['x'])""")
    edit(p/'r071/respond71.py','                with lock:return choose(read,args,kw)','''                from r072 import traces72
                with lock:return traces72.commit(choose(read,args,kw),memory._state.get())''')
    note=p/'README.md'
    note.write_text('# R072 · Remember an earlier bar after the hand moves away\n\nCarry only the verified bass and overlapping upper intervals needed to hear the last 16 written attacks. Finger travel and the playing clock still use their original hand. No new arguments. Earlier credits and parameters apply.\n\n'+note.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'072')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r072/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
