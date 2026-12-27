"""Let an explicit bass turn inherit the ordinary hands."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE.parent))
from round025.build import edit,hashes,seal
import shutil
PIN='c72976bf240740682c77b42135452cd0d49a6e0e303481c51f882e0519324769'
PARENT=ROOT/'local/round046/player-6c38808a3485.zip'
WORK=ROOT/'local/round047'

def stage(player):
    if sha256(PARENT.read_bytes()).hexdigest()!=PIN:raise ValueError('Unrecognized R046')
    with zipfile.ZipFile(PARENT) as z:
        files=json.loads(z.read('r046/manifest.json'))['files']
        z.extractall(player,sorted(files))
    if hashes(player)!=files:raise ValueError('Parent failed verification')
    reader=player/'reader.py'
    edit(reader,'ContinuoNet R046','ContinuoNet R047')
    edit(reader,'def round046(','def round047(')
    edit(reader,'round045 = round046','round045 = round046 = round047')
    edit(reader,'verified46 = verified45','verified47 = verified46 = verified45')
    edit(reader,"model='R046'","model='R047'")
    stroke=player/'r024/strokes/strokes24.py'
    edit(stroke,"trace['model']!='R046'","trace['model']!='R047'")
    edit(stroke,'untreated R046 reference','untreated R047 reference')
    (player/'r047').mkdir()
    shutil.copyfile(HERE/'bass47.py',player/'r047/bass47.py')
    edit(reader,'from r043 import rehearse43','from r043 import rehearse43\nfrom r047 import bass47')
    edit(reader,'@rehearse43.classify','@bass47.ordered(_LOCK)\n@rehearse43.classify')

if __name__=='__main__':print(seal(stage,WORK,PIN,'047'))
