"""Seal one reader with a measured, optional arrival gesture."""
from pathlib import Path
from hashlib import sha256
import json,sys,zipfile,shutil
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE.parent))
from round025.build import edit,hashes,seal
PIN='1381c4849d4257bfe8f5f8aafb67e65f43bcc8429a8dae0976a691e6e0ebc8c6'
PARENT=ROOT/'local/round036/player-cda27cae649a.zip'

def stage(player):
    if sha256(PARENT.read_bytes()).hexdigest()!=PIN:raise ValueError('Unrecognized R036')
    with zipfile.ZipFile(PARENT) as z:
        files=json.loads(z.read('r036/manifest.json'))['files']
        z.extractall(player,sorted(files))
    if hashes(player)!=files:raise ValueError('Parent failed verification')
    folder=player/'r038'
    (folder/'learning').mkdir(parents=True)
    shutil.copyfile(HERE/'answer38.py',folder/'answer38.py')
    for ext,expected in [('py','13c12fc83497367806e9332a25290e57ff526b684321d023e92c3e649f9cd5c6'),
                         ('json','0e366456ff98eda9062751280f10394c21feb0d8ce6dd7edc08534db2aaa9a78')]:
        rel='learning/rank38.'+ext
        if sha256((HERE/rel).read_bytes()).hexdigest()!=expected:raise ValueError('Ranker changed')
        shutil.copyfile(HERE/rel,folder/rel)
    reader=player/'reader.py'
    edit(reader,'ContinuoNet R036','ContinuoNet R038')
    edit(reader,'def round036(','def round038(')
    edit(reader,'round034 = round036','round034 = round036 = round038')
    edit(reader,'verified36 = verified34','verified38 = verified36 = verified34')
    edit(reader,"model='R036'","model='R038'")
    edit(reader,'from r030 import measured30','from r030 import measured30\nfrom r038 import answer38')
    edit(reader,'@measured30.carry(_LOCK)','@measured30.carry(_LOCK)\n@answer38.planned(_LOCK)')
    edit(player/'r030/measured30.py',"'opening','upper'","'opening','upper','answer'")
    stroke=player/'r024/strokes/strokes24.py'
    edit(stroke,"trace['model']!='R036'","trace['model']!='R038'")
    edit(stroke,'untreated R036 reference','untreated R038 reference')
    edit(player/'r028/ground28.py','        return trial\n    for extra in attempts:',"""        from r038 import answer38
        answer38.observe(base,trace['ground28'])
        return trial
    for extra in attempts:""")

if __name__=='__main__':print(seal(stage,ROOT/'local/round038',PIN,'038'))
