"""Apply measured history on complete returns of the written ground."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile,shutil
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE.parent))
from round025.build import edit,hashes,seal
PIN='e6a92a90f964bddeca40fd9a7005a5454688708e02c7f2b83783f4bd3ef4d691'
PARENT=ROOT/'local/round050/player-6e58f7de94af.zip'
WORK=ROOT/'local/round051'

def stage(player):
    if sha256(PARENT.read_bytes()).hexdigest()!=PIN:raise ValueError('Unrecognized R050')
    with zipfile.ZipFile(PARENT) as z:
        files=json.loads(z.read('r050/manifest.json'))['files']
        z.extractall(player,sorted(files))
    if hashes(player)!=files:raise ValueError('Parent failed verification')
    reader=player/'reader.py'
    edit(reader,'ContinuoNet R050','ContinuoNet R051')
    edit(reader,'def round050(','def round051(')
    edit(reader,'round049 = round050','round049 = round050 = round051')
    edit(reader,'verified50 = verified49','verified51 = verified50 = verified49')
    edit(reader,"model='R050'","model='R051'")
    stroke=player/'r024/strokes/strokes24.py'
    edit(stroke,"trace['model']!='R050'","trace['model']!='R051'")
    edit(stroke,'untreated R050 reference','untreated R051 reference')
    (player/'r051').mkdir()
    shutil.copyfile(HERE/'ground51.py',player/'r051/ground51.py')
    measured=player/'r030/measured30.py'
    edit(measured,"    return decoded","""    from r051 import ground51
    ground51.incoming(prior,decoded)
    return decoded""")
    edit(measured,"    body['history30']=clean","""    body['history30']=clean
    from r051 import ground51
    width=ground51.boundary(p,clean)
    if width:
        body['ground51']=width""")
    edit(player/'r047/bass47.py',"    body['history30']=deepcopy(before['history30'])","""    body['history30']=deepcopy(before['history30'])
    if 'ground51' in before:
        body['ground51']=before['ground51']""")
    m=player/'r042/memory42.py'
    edit(m,'from r030 import measured30 as measured','from r030 import measured30 as measured\nfrom r051 import ground51')
    edit(m,'def opportunities(p,prior,seen):','def opportunities(p,prior,seen,width=None):')
    edit(m,"""        if lag is None:
            continue
        xs=""","""        extra={}
        if lag is None and len(history)>=8:
            lag=ground51.match(p,prior,seen,j,width)
            if lag:
                extra['kind']='ground51'
        if lag is None:
            continue
        xs=""")
    edit(m,"cue=int(xs[-lag][0]+.5))","cue=int(xs[-lag][0]+.5),**extra)")
    edit(m,"    offers=list(opportunities(base,prior,seen))","""    token_in=(kw.get('continuation') or {}).get('after')
    width=token_in['body'].get('ground51') if token_in else None
    offers=list(opportunities(base,prior,seen,width))
    offers.sort(key=lambda site:'kind' in site)""")

if __name__=='__main__':print(seal(stage,WORK,PIN,'051'))
