"""Seal R031 on the frozen R030 parent. No new automatic placement model."""
from pathlib import Path
from hashlib import sha256
import json,sys,zipfile,shutil
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE.parent))
from round025.build import edit,hashes,seal
PIN='88711d30e072f45de4ebb057dc7f3d199b6528ba010cf86442014eb683911e06'
PARENT=ROOT/'local/round030/player-aaf652a923e2.zip'


def stage(player):
    if sha256(PARENT.read_bytes()).hexdigest()!=PIN:
        raise ValueError('Unrecognized R030')
    with zipfile.ZipFile(PARENT) as z:
        files=json.loads(z.read('r030/manifest.json'))['files']
        z.extractall(player,sorted(files))
    if hashes(player)!=files:
        raise ValueError('Parent failed verification')
    folder=player/'r031'
    folder.mkdir()
    shutil.copyfile(HERE/'commit31.py',folder/'commit31.py')
    reader=player/'reader.py'
    edit(reader,'ContinuoNet R030','ContinuoNet R031')
    edit(reader,'def round030(','def round031(')
    edit(reader,'round029 = round030','round029 = round030 = round031')
    edit(reader,'verified30 = verified29','verified31 = verified30 = verified29')
    edit(reader,"model='R030'","model='R031'")
    stroke=player/'r024/strokes/strokes24.py'
    edit(stroke,"trace['model']!='R030'","trace['model']!='R031'")
    edit(stroke,'untreated R030 reference','untreated R031 reference')
    turn=player/'r024/bank/turn24.py'
    edit(turn,'from . import policy, safe24','from . import policy, safe24\nfrom r031 import commit31')
    edit(turn,"        if p['instrument']!='harpsichord':","""        if commit31.preview(s.event):
            reason='discarded preview'
        elif p['instrument']!='harpsichord':""")
    edit(turn,'            q=_try(p,r,log)','''            trial=dict(log)
            q=_try(p,r,trial)
            commit31.projected(q,trial)
            log=trial''')
    join=player/'r029/join29.py'
    edit(join,'from .contact import contact29','from .contact import contact29\nfrom r031 import commit31')
    edit(join,"                return read(*args,**kw)","""                with commit31.window(None,None):
                    return read(*args,**kw)""")
    edit(join,'            with lock:\n                first=read(*args,**kw)',
              '            with lock,commit31.window(continuation,projection):\n                first=read(*args,**kw)')
    edit(join,"    result=retain(merged,state,p,last,due,keep is None)","""    result=retain(merged,state,p,last,due,keep is None)
    body=result['body']
    commit31.check(p['round024'].get('pince'),body['physical']['rows'],body['starts'][-1])""")


if __name__=='__main__':
    print(seal(stage,ROOT/'local/round031',PIN,'031'))
