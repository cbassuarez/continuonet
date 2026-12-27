"""Preserve literal directed handoffs when reserving a Phrygian approach."""
from pathlib import Path
from hashlib import sha256
import sys,json,shutil,zipfile
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE.parent))
from round025.build import edit,hashes,seal
PIN='00d7deb5434984e56b45cce8a995bfe560262829328411f35e4340a35c94683e'
PARENT=ROOT/'local/round043/player-5e8929a885f9.zip'
WORK=ROOT/'local/round044'

def stage(player):
    if sha256(PARENT.read_bytes()).hexdigest()!=PIN:raise ValueError('Unrecognized R043')
    with zipfile.ZipFile(PARENT) as z:
        files=json.loads(z.read('r043/manifest.json'))['files']
        z.extractall(player,sorted(files))
    if hashes(player)!=files:raise ValueError('Parent failed verification')
    folder=player/'r044'
    folder.mkdir()
    shutil.copyfile(HERE/'back44.py',folder/'back44.py')
    reader=player/'reader.py'
    edit(reader,'ContinuoNet R043','ContinuoNet R044')
    edit(reader,'def round043(','def round044(')
    edit(reader,'round042 = round043','round042 = round043 = round044')
    edit(reader,'verified43 = verified42','verified44 = verified43 = verified42')
    edit(reader,"model='R043'","model='R044'")
    stroke=player/'r024/strokes/strokes24.py'
    edit(stroke,"trace['model']!='R043'","trace['model']!='R044'")
    edit(stroke,'untreated R043 reference','untreated R044 reference')
    edit(player/'r028/ground28.py',"""    x=e.path[i]
    y=tuple(m+steps[(m-root)%12] for m in x)""","""    from r044 import back44
    back44.plan(e,i,row,protect)
    x=e.path[i]
    y=tuple(m+steps[(m-root)%12] for m in x)""")
    join=player/'r029/join29.py'
    edit(join,'                jobs=[(mode,False) for mode in modes]',"""                from r044 import back44
                wanted=back44.promises(first,required) if rehearse else set()
                pivots=set()
                discarded=[]
                jobs=[(mode,False) for mode in modes]""")
    edit(join,"""                        p,outcome=attempt(mode)
                        if rehearse:
                            flags=rehearse43.compare(first,p,required,pinned)""",
        """                        with back44.preserve(first,pivots) if pivots else nullcontext():
                            p,outcome=attempt(mode)
                        if rehearse:
                            flags=rehearse43.compare(first,p,required,pinned)
                            missing=back44.lost(p,wanted)
                            if missing:
                                require(set(missing)-pivots,'Missing marked direction')
                                pivots.update(missing)
                                discarded.append(p['round024']['sha256'])
                                with back44.preserve(first,pivots):
                                    p,outcome=attempt(mode)
                                flags=rehearse43.compare(first,p,required,pinned)
                                require(not back44.lost(p,wanted),'Changed marked direction')""")
    edit(join,"""                    if not standalone:
                        trace['join29']""","""                    if pivots:
                        trace['back44']=dict(directions=sorted(pivots),protected=sorted(wanted),
                                             discarded=discarded)
                    if not standalone:
                        trace['join29']""")
    edit(join,"""                trace['rehearsal43']=dict(reference=base,mode='unresolved'""","""                if pivots:
                    trace['back44']=dict(directions=sorted(pivots),protected=sorted(wanted),
                                         discarded=discarded,unresolved=True)
                trace['rehearsal43']=dict(reference=base,mode='unresolved'""")

if __name__=='__main__':print(seal(stage,WORK,PIN,'044'))
