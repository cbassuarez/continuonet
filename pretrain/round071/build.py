"""Pin R069 and let a recurring bass inform the normal right-hand decision."""
from pathlib import Path
from hashlib import sha256
import sys,shutil,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round069/player-1b6cb4b6af96.zip'
PIN='e33d76b7a045cabbdf245d8b275150643b2715a6f850fdc03bfb438536b1d1f0'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r069/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    dest=p/'r071'
    dest.mkdir()
    prev=D.parent/'round070'
    for module in ['motif70.py','phrase70.json']:shutil.copyfile(prev/module,dest/module)
    for module in ('respond71.py','finger71.py','chance71.py','recent71.json'):shutil.copyfile(D/module,dest/module)
    helper=dest/'motif70.py'
    data=helper.read_text()
    assert data.count('def bias(')==1 and data.count('def bearing(')==1
    data=data[:data.index('def bearing(')]+data[data.index('def phrase('):data.index('def bias(')]
    data=data[:data.index('def pulse(')]+data[data.index('def features('):]
    data=data.replace('import meter12','from .chance71 import pulse')
    helper.write_text(data.replace('lru_cache,wraps','lru_cache').rstrip()+'\n')
    reader=p/'reader.py'
    for a,b in [('ContinuoNet R069','ContinuoNet R071'),('def round069(','def round071('),
        ('round068 = round069','round068 = round069 = round071'),
        ('verified69 = verified68','verified71 = verified69 = verified68'),("model='R069'","model='R071'")]:
        edit(reader,a,b)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R069'","trace['model']!='R071'")
    edit(st,'untreated R069 reference','untreated R071 reference')
    edit(reader,'from r050 import style50','from r050 import style50\nfrom r071 import respond71')
    edit(reader,'@answer38.planned(_LOCK)','@respond71.listen(_LOCK)\n@answer38.planned(_LOCK)')
    edit(p/'voice14.py','        if cfg is not None and candidates:g=2',
        '        from r071 import respond71\n        g=respond71.entry(self,i,g)\n        if cfg is not None and candidates:g=2')
    edit(p/'play.py','        kb.commit(chosen,i,end)',
        '        from r071 import respond71\n        if not (probe or omitted):chosen=respond71.project(kb.right,i,chosen)\n        kb.commit(chosen,i,end)')
    edit(p/'play.py','    env.clock33=plan69.reserve(env,clock33)',
        '    from r071 import respond71\n    env.clock33=respond71.reserve(env,plan69.reserve(env,clock33))')
    edit(p/'play.py','        protected42=memory42.anchor(k)',
        '        from r071 import respond71\n        protected42=memory42.anchor(k) or respond71.anchor(k)')
    edit(p/'play.py','            from r042 import memory42\n            events.append((t,memory42.bass_end(k,m,stop)',
         '            from r042 import memory42\n            from r071 import respond71\n            events.append((t,respond71.bass(k,m,memory42.bass_end(k,m,stop))')
    note=p/'README.md'
    note.write_text('# R071 · Remember motion over a returning bass\n\nOne reader. At a two-bar return in 3/4 the deciding hand can hear a prior pulse in a transposed or displaced phrase. The shared ornament gate carries a signed 8-bit contribution from seven public-domain editions credited in r071/phrase70.json. All earlier credits apply.\n\n'+note.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'071')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r071/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
