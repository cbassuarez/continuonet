"""Prepare one chord earlier only after the unmodified ordinary reservation search fails."""
from pathlib import Path
from hashlib import sha256
import json,sys,zipfile,shutil
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE.parent))
from round025.build import edit,hashes,seal
PIN='4ee217df1fd48d93955a36c4fb3e89c5826b62b9984e1fa3788879ea41cfe259'
PARENT=ROOT/'local/round034/player-8b73aed4d16c.zip'

def stage(player):
    if sha256(PARENT.read_bytes()).hexdigest()!=PIN:raise ValueError('Unrecognized R034')
    with zipfile.ZipFile(PARENT) as z:
        files=json.loads(z.read('r034/manifest.json'))['files']
        z.extractall(player,sorted(files))
    if hashes(player)!=files:raise ValueError('Parent failed verification')
    folder=player/'r036'
    folder.mkdir()
    shutil.copyfile(HERE/'prepare36.py',folder/'prepare36.py')
    reader=player/'reader.py'
    edit(reader,'ContinuoNet R034','ContinuoNet R036')
    edit(reader,'def round034(','def round036(')
    edit(reader,'round033 = round034','round033 = round034 = round036')
    edit(reader,'verified34 = verified33','verified36 = verified34 = verified33')
    edit(reader,"model='R034'","model='R036'")
    stroke=player/'r024/strokes/strokes24.py'
    edit(stroke,"trace['model']!='R034'","trace['model']!='R036'")
    edit(stroke,'untreated R034 reference','untreated R036 reference')
    edit(player/'r029/join29.py','            with lock,commit31.window(continuation,projection):',
        '''            from r036 import prepare36
            with lock,commit31.window(continuation,projection),prepare36.streaming():''')
    target=player/'r028/ground28.py'
    edit(target,'    for extra in attempts:', '''    from r036 import prepare36
    cut=prepare36.boundary(base,first['slot'])
    offers=[]
    def accept(trial,extra,boundary):
        trace=trial['round022']
        label(trace['details']['approaches'])
        trace['changed']=True
        if 'coverage24' in original:
            trace['coverage24']=original['coverage24']
        trace['ground28']=dict(audit,selected=True,start=boundary,held=sorted(required),
                               suppressed=sorted(extra),pinned=len(commitments(base,boundary)))
        if boundary!=start:
            trace['ground28'].update(earlier=True,approach=start)
        return trial
    for extra in attempts:
        trial=None''')
    edit(target,'            retry={first[\'slot\']}', '''            if trial is not None and cut is not None:
                offers.append((trial,muted,extra))
            retry={first['slot']}''')
    edit(target,"""        trace=trial['round022']
        label(trace['details']['approaches'])
        trace['changed']=True
        if 'coverage24' in original:
            trace['coverage24']=original['coverage24']
        trace['ground28']=dict(audit,selected=True,start=start,held=sorted(required),
                               suppressed=sorted(extra),pinned=len(commitments(base,start)))
        return trial
    return base""","""        return accept(trial,extra,start)
    return prepare36.rescue(base,offers,cut,prove,accept)""")

if __name__=='__main__':print(seal(stage,ROOT/'local/round036',PIN,'036'))
