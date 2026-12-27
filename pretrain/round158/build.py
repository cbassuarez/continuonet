"""Build R158 from the pinned R157 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round157/player-78bd73e11257.zip'
PIN='9485c36e21673f1fa2774dd9f196c0bee0707331efd0f9a725e1e2e918d067f8'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r157/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r158').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R157','ContinuoNet R158'),('def round157(','def round158('),
        (' = round157\n',' = round157 = round158\n'),
        ('verified23 = verified157 =','verified23 = verified158 = verified157 ='),("model='R157'","model='R158'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R157'","trace['model']!='R158'")
    edit(st,'untreated R157 reference','untreated R158 reference')
    (p/'r158/turn158.py').write_bytes((D/'turn158.py').read_bytes())
    m=p/'r155/move155.py'
    edit(m,'from r157 import octave157','from r157 import octave157\nfrom r158 import turn158')
    edit(m,"def trial(original):\n    token=_moving.set(ring156.obligations(original))","""def trial(original,position):
    source=ring156.obligations(original)
    token=_moving.set(source if position is None else {position:source[position]})""")
    edit(m,"    offers=list(offer(seq,a,b,words,forecast))","""    if offer is octave157.replies and any(len(w)==4 for w in words):
        offers=list(turn158.arch(seq,a,b,forecast))
    else:offers=list(offer(seq,a,b,words,forecast))""")
    edit(m,'    if not _moving.get()or len(line)<MINIMUM or mode not in MODES:return',
        '    if not _moving.get()or i not in _moving.get()or len(line)<MINIMUM or mode not in MODES:return')
    f=p/'r054/perform54.py'
    body=f.read_text()
    pos=body.index("                    try:",body.index('if move155.wanted'))
    end=body.index("                if explicit or plans:",pos)
    old=body[pos:end]
    arm=old.replace('move155.trial(result)','move155.trial(result,position)').replace(
        '                    except (ValueError,AssertionError) as exc:',
        '                        break\n                    except (ValueError,AssertionError) as exc:')
    trial="""                    from r158 import turn158
                    for position in turn158.attempts(result,move155.MINIMUM):
"""
    edit(f,old,trial+''.join('    '+s for s in arm.splitlines(True)))
    doc=p/'README.md'
    doc.write_text("# R158 · Recover the earlier phase of an arch after two short returns.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'158')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r158/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
