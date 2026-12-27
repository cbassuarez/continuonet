"""Normalize the notation before the existing reader and independent checker."""
from pathlib import Path
from hashlib import sha256
import sys,shutil,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round072/player-0c5f0348f251.zip'
PIN='69013d72cc54b90c13145335d5f618d5a03b211275f16c3af5fa9537926d2fc1'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r072/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    dest=p/'r073'
    dest.mkdir()
    shutil.copyfile(D/'notation73.py',dest/'notation73.py')
    reader=p/'reader.py'
    for a,b in [('ContinuoNet R072','ContinuoNet R073'),('def round072(','def round073('),
        ('round071 = round072','round071 = round072 = round073'),
        ('verified72 = verified71','verified73 = verified72 = verified71'),("model='R072'","model='R073'")]:
        edit(reader,a,b)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R072'","trace['model']!='R073'")
    edit(st,'untreated R072 reference','untreated R073 reference')
    edit(reader,'from r071 import respond71','from r071 import respond71\nfrom r073 import notation73')
    edit(reader,'@respond71.listen(_LOCK)','@notation73.shared\n@respond71.listen(_LOCK)')
    edit(p/'r072/traces72.py',"w[0]!='3/4'","w[0]not in ('3/4','3','3.0')")
    f=p/'figures.py'
    edit(f,'from train import fam,Prior','from train import fam,Prior\nfrom r073 import notation73')
    edit(f,'    raw=stack(symbol);role=fam(raw)','    raw=stack(notation73.third(name,symbol,sig));role=fam(raw)')
    edit(f,'        return text,False','        return notation73.expand(text,key),False')
    edit(f,"    return ' '.join(t if t=='|' else next(it)+':'+t for t in tokens),bass is None",
         "    return notation73.expand(' '.join(t if t=='|' else next(it)+':'+t for t in tokens),key),bass is None")
    edit(p/'figcheck.py',"""                if stack in ALTER:
                    stack+='3'""","""                if stack in ALTER:
                    own=key.get(LETTERS[(base+2)%7],0)
                    if (stack=='#' and own==-1) or (stack=='b' and own==1):stack='n'
                    stack+='3'""")
    note=p/'README.md'
    note.write_text('# R073 · Quarter meters and a lone accidental\n\nA lone sharp above a bass cancels a signature flat on its third. A lone flat cancels a signature sharp. Numbered native alterations keep their literal spelling. Quarter counts 2, 3 and 4 and their explicit quarter signatures lead to the same reader. The preceding performance credits apply.\n\n'+note.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'073')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r073/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
