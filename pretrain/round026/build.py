"""Add the committed release schedule to the single guarded cadence path."""
from hashlib import sha256
import json
from pathlib import Path
import shutil,sys,zipfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE.parent))
from round025.build import edit,hashes,seal

PIN='f2a3478e876e45a165e5bbf1b3862e4f565a643198040ede7bc0d4fbf058b13f'
PARENT=ROOT/'local/round025/player-1acd560c21ab.zip'


def stage(player):
    if sha256(PARENT.read_bytes()).hexdigest()!=PIN:
        raise ValueError('Unrecognized R025 archive')
    with zipfile.ZipFile(PARENT) as z:
        files=json.loads(z.read('r025/manifest.json'))['files']
        z.extractall(player,sorted(files))
    if hashes(player)!=files:
        raise ValueError('R025 contents changed')
    target=player/'r026/binds/binds26.py'
    target.parent.mkdir(parents=True)
    shutil.copyfile(HERE/'binds/binds26.py',target)
    reader=player/'reader.py'
    edit(reader,'ContinuoNet R025','ContinuoNet R026')
    edit(reader,'def round025(','def round026(')
    edit(reader,'round024 = round025','round024 = round025 = round026')
    edit(reader,'verified25 = verified24','verified26 = verified25 = verified24')
    edit(reader,"model='R025'","model='R026'")
    strokes=player/'r024/strokes/strokes24.py'
    edit(strokes,"trace['model']!='R025'","trace['model']!='R026'")
    edit(strokes,'untreated R025 reference','untreated R026 reference')
    edit(reader,'                p=anticipate25.plan(p,packet,respond)','''                from r026.binds import binds26
                p=anticipate25.plan(p,packet,respond)
                p=binds26.plan(p,packet,respond)''')


def build():
    return seal(stage,ROOT/'local/round026',PIN,'026')


if __name__=='__main__':
    print(build())
