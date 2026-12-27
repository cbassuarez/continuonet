"""Carry a local fifth through the single ending choice."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round075/player-d7c9f2b4050f.zip'
PIN='f03f9baf54c1b1b3afe7fdbd9a75ddc266c992aecc98c28f907edbabe9b6d43e'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r075/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r077').mkdir()
    reader=p/'reader.py'
    for a,b in [('ContinuoNet R075','ContinuoNet R077'),('def round075(','def round077('),
        ('round073 = round075','round073 = round075 = round077'),
        ('verified75 = verified73','verified77 = verified75 = verified73'),("model='R075'","model='R077'")]:
        edit(reader,a,b)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R075'","trace['model']!='R077'")
    edit(st,'untreated R075 reference','untreated R077 reference')
    (p/'r077/landing77.py').write_bytes((D/'landing77.py').read_bytes())
    hand=p/'r024/arrival24.py'
    edit(hand,"        record['refusals']=[]","        record['refusals']=[]\n        waiting=None")
    edit(hand,"            try:\n                with retained(base,row)", """            candidate=None
            try:
                with retained(base,row)""")
    edit(hand,"                record['refusals'].append(dict(suppressed=list(extra),reach=retry,", """                if candidate is not None and not extra and waiting is None and str(exc)=='Earlier fingers required':
                    waiting=candidate
                record['refusals'].append(dict(suppressed=list(extra),reach=retry,""")
    edit(hand,"            record['declined']=record['refusals'][-1]['reason']", """            from r077 import landing77
            step=landing77.prepare(base,waiting,row) if waiting is not None else None
            if step:
                base=waiting
                trace=base['round022']
                trace['changed']=True
                record.update(selected=base['structure'][-1]['voicing'],suppressed=[],reach=False,preparation77=step)
            else:
                record['declined']=record['refusals'][-1]['reason']""")
    route=p/'r054/perform54.py'
    edit(route,"                if s['b']%12==root:", """                from r077 import landing77
                if s['b']%12==root or landing77.fifth(base,root):""")
    edit(route,"    guard55.preserve(base,p,flow,marks,keep)", """    guard55.preserve(base,p,flow,marks,keep)
    if ending:
        from r077 import landing77
        fifth=landing77.check(base,p,ns)
        if fifth:marks['ending']['fifth']=fifth""")
    doc=p/'README.md'
    doc.write_text('# R077 · The last fifth\n\nA fully written arrival on the primary fifth can take the ordinary closing decision. An unresolved terminal octave can reserve one finger on an earlier attack before playback.\n\n'+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'077')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r077/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
