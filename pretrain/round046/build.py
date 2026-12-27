"""Add the earlier grip check behind the uncommitted whole-score search."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE.parent))
from round025.build import edit,hashes,seal
from round046.lead.install import apply
PIN='84285b9549e36048c94be14ba5810b7a326161519a8fa328bda4c99ffff861e4'
PARENT=ROOT/'local/round045/player-6dd3c984d187.zip'
WORK=ROOT/'local/round046'

def stage(player):
    if sha256(PARENT.read_bytes()).hexdigest()!=PIN:raise ValueError('Unrecognized R045')
    with zipfile.ZipFile(PARENT) as z:
        files=json.loads(z.read('r045/manifest.json'))['files']
        z.extractall(player,sorted(files))
    if hashes(player)!=files:raise ValueError('Parent failed verification')
    reader=player/'reader.py'
    edit(reader,'ContinuoNet R045','ContinuoNet R046')
    edit(reader,'def round045(','def round046(')
    edit(reader,'round044 = round045','round044 = round045 = round046')
    edit(reader,'verified45 = verified44','verified46 = verified45 = verified44')
    edit(reader,"model='R045'","model='R046'")
    stroke=player/'r024/strokes/strokes24.py'
    edit(stroke,"trace['model']!='R045'","trace['model']!='R046'")
    edit(stroke,'untreated R045 reference','untreated R046 reference')
    apply(player,edit)

if __name__=='__main__':print(seal(stage,WORK,PIN,'046'))
