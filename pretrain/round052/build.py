"""Time a single existing rising harpsichord grip on the ordinary reading."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile,shutil
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE.parent))
from round025.build import edit,hashes,seal
PIN='d94ec6fc4371d3237cf9d22108861b58743d94188c12ea4fbb020bec197bed80'
PARENT=ROOT/'local/round051/player-1a7ca55fea43.zip'
WORK=ROOT/'local/round052'

def stage(player):
    if sha256(PARENT.read_bytes()).hexdigest()!=PIN:raise ValueError('Unrecognized R051')
    with zipfile.ZipFile(PARENT) as z:
        files=json.loads(z.read('r051/manifest.json'))['files']
        z.extractall(player,sorted(files))
    if hashes(player)!=files:raise ValueError('Parent failed verification')
    reader=player/'reader.py'
    edit(reader,'ContinuoNet R051','ContinuoNet R052')
    edit(reader,'def round051(','def round052(')
    edit(reader,'round050 = round051','round050 = round051 = round052')
    edit(reader,'verified51 = verified50','verified52 = verified51 = verified50')
    edit(reader,"model='R051'","model='R052'")
    stroke=player/'r024/strokes/strokes24.py'
    edit(stroke,"trace['model']!='R051'","trace['model']!='R052'")
    edit(stroke,'untreated R051 reference','untreated R052 reference')
    (player/'r052').mkdir()
    shutil.copyfile(HERE/'roll52.py',player/'r052/roll52.py')
    edit(player/'r030/measured30.py',"        x=list(row['x'])","""        require(type(row['written'][1]) is int and row['written'][1]>=0,
                'Malformed written return')
        x=list(row['x'])""")
    edit(player/'r047/bass47.py',"""            if (upper is None)==(choice is None):
                return read(*args,**kw)""","""            if (upper is None)==(choice is None):
                if not rehearse43.ordinary(kw) or kw.get('florid')==0:
                    return read(*args,**kw)
                from r052 import roll52
                with lock:
                    p=read(*args,**kw)
                    request=kw.get('continuation')
                    with commit31.window(request,None):
                        return roll52.apply(p,request)""")

if __name__=='__main__':print(seal(stage,WORK,PIN,'052'))
