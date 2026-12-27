"""Add the continuation planner to the single R028 reader."""
from hashlib import sha256
from pathlib import Path
import json,shutil,sys,zipfile
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE.parent))
from round025.build import edit,hashes,seal
PIN='33135910ab80b8ee31210887d2e33d3935ab1df51ab4dd0fa00c8d204688f7c0'
PARENT=ROOT/'local/round028/player-63e9d31926b2.zip'

def stage(player):
    if sha256(PARENT.read_bytes()).hexdigest()!=PIN:
        raise ValueError('Unrecognized R028')
    with zipfile.ZipFile(PARENT) as z:
        files=json.loads(z.read('r028/manifest.json'))['files']
        z.extractall(player,sorted(files))
    if hashes(player)!=files:
        raise ValueError('Parent failed verification')
    folder=player/'r029'
    for name in ('join29.py','contact/contact29.py'):
        (folder/name).parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(HERE/name,folder/name)
    assert sha256((folder/'contact/contact29.py').read_bytes()).hexdigest()=='317bb70c617cb728be1974c5973361a958ba7d10fc3683109fcbd681baae45e3'
    reader=player/'reader.py'
    edit(reader,'ContinuoNet R028','ContinuoNet R029')
    edit(reader,'def round028(','def round029(')
    edit(reader,'round027 = round028','round027 = round028 = round029')
    edit(reader,'verified28 = verified27','verified29 = verified28 = verified27')
    edit(reader,"model='R028'","model='R029'")
    edit(reader,'from r023.core import respond','from r023.core import respond\nfrom r029 import join29')
    edit(reader,'@guard25.paired(_LOCK,NoReading)','@join29.linked(_LOCK,NoReading)\n@guard25.paired(_LOCK,NoReading)')
    stroke=player/'r024/strokes/strokes24.py'
    edit(stroke,"trace['model']!='R028'","trace['model']!='R029'")
    edit(stroke,'untreated R028 reference','untreated R029 reference')


if __name__=='__main__':
    print(seal(stage,ROOT/'local/round029',PIN,'029'))
