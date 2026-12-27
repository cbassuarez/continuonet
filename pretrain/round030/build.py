"""Build the R030 research player from the exact verified R029 archive."""
from pathlib import Path
from hashlib import sha256
import json,sys,zipfile,shutil
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE.parent))
from round025.build import edit,hashes,seal
from round030.edits import module
PIN='a3a2707f420df4f054987fc72766dd832c169a9979e14e06e9b3b9b03a1c64f8'
PARENT=ROOT/'local/round029/player-1d47a3183c3d.zip'


def stage(player):
    if sha256(PARENT.read_bytes()).hexdigest()!=PIN:
        raise ValueError('Unrecognized R029')
    with zipfile.ZipFile(PARENT) as z:
        files=json.loads(z.read('r029/manifest.json'))['files']
        z.extractall(player,sorted(files))
    if hashes(player)!=files:
        raise ValueError('Parent failed verification')
    module.apply(player,edit)
    folder=player/'r030'
    folder.mkdir()
    shutil.copyfile(HERE/'measured30.py',folder/'measured30.py')
    reader=player/'reader.py'
    edit(reader,'ContinuoNet R029','ContinuoNet R030')
    edit(reader,'def round029(','def round030(')
    edit(reader,'round028 = round029','round028 = round029 = round030')
    edit(reader,'verified29 = verified28','verified30 = verified29 = verified28')
    edit(reader,"model='R029'","model='R030'")
    edit(reader,'from r029 import join29','from r029 import join29\nfrom r030 import measured30')
    edit(reader,'@join29.linked(_LOCK,NoReading)','@measured30.carry(_LOCK)\n@join29.linked(_LOCK,NoReading)')
    voice=player/'voice20.py'
    edit(voice,'        z=echo25.adjust(self,i,head,z)','''        z=echo25.adjust(self,i,head,z)
        from r030 import measured30
        z=measured30.apply(self,i,head,z)''')
    stroke=player/'r024/strokes/strokes24.py'
    edit(stroke,"trace['model']!='R029'","trace['model']!='R030'")
    edit(stroke,'untreated R029 reference','untreated R030 reference')


if __name__=='__main__':
    print(seal(stage,ROOT/'local/round030',PIN,'030'))
