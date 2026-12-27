"""Build R104 from the pinned R095 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round095/player-bcd0512ed938.zip'
PIN='c24f96b28862415f426aa925673cec82c6db54450a005285bf85b22e1a03a5ce'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r095/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r104').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R095','ContinuoNet R104'),('def round095(','def round104('),
        (' = round095\n',' = round095 = round104\n'),
        ('verified23 = verified95 =','verified23 = verified104 = verified95 ='),("model='R095'","model='R104'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R095'","trace['model']!='R104'")
    edit(st,'untreated R095 reference','untreated R104 reference')
    (p/'r104/bass104.py').write_bytes((D/'bass104.py').read_bytes())
    # Reuse the explicit lower return without changing its limits, finger order or log.
    safe=p/'r024/bank/safe24.py'
    for x,y in [
        ('slot, policy_fn):','slot, policy_fn, *, maximum=1.5, direction=-1, wait=0):'),
        ('duration <= 1.5','duration <= maximum'),
        ('scale(slot, m, 1).get(-1)','scale(slot, m, 1).get(direction)'),
        ('ticks(first)','ticks(first+wait)'),('ticks(first+second)','ticks(first+second+wait)'),
        ('if end-back <','if (wait and (turn-lo)*3>end-lo) or end-back <'),
        ('a >= lo+ticks(58)','a >= max(lo+ticks(58),turn-ticks(75))'),
        ("if a < back and b > turn and (n['m']-lower)%12 in (1, 11):",
         """if direction>0 and a < back and b > turn and n['m']-lower<9:
            return out, 'crowded upper neighbor'
        if a < back and b > turn and (n['m']-lower)%12 in (1, 11):""")]:
        edit(safe,x,y)
    turn=p/'r024/bank/turn24.py'
    edit(turn,"((aux,'lower'),(back,'ornament'))","((aux,'upper' if aux[2]>original[2] else 'lower'),(back,'ornament'))")
    old=turn.read_text()
    a=old.index('    protected={i for a,b,')
    b=old.index('    slots=figures.read',a)
    protect=old[a:b]
    edit(turn,protect,'    protected=locked(p)\n')
    with turn.open('a')as out:
        out.write("\n\ndef locked(p):\n    trace=p['round024']\n"+protect+"    return protected\n")
    a=old.index('    passing=False')
    b=old.index('    if not passing:',a)
    edit(turn,old[a:b],"""    if log.get('spontaneous'):
        from r104.bass104 import fingers
        f=fingers(log,anchor,witness,notes,tempos,ppq)
        passing=f is not None
    else:
"""+''.join('    '+line+'\n' for line in old[a:b].splitlines()))
    edit(turn,'# Keep all existing fingers, even after the return. Search only the two inserted keys.',
        '# Only an automatic gesture can also refinger its own principal.')
    edit(p/'r047/bass47.py',"r=dict(r,end=origin+end)","r=dict(r,end=origin+end,finger=log.get('original_finger',r['finger']))")
    edit(p/'r071/respond71.py','with lock:return traces72.commit(choose(read,args,kw),memory._state.get())',
        """from r104 import bass104
                with lock:
                    p=choose(read,args,kw)
                    return traces72.commit(bass104.offer(p,kw),memory._state.get())""")
    doc=p/'README.md'
    doc.write_text("# R104 · Sparse bass neighbors in florid playing. Keep the upper part and all unrelated fingers fixed.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'104')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r104/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
