"""Pass a single style value to both ordinary placement and controlled pulse studies."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile,shutil
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE.parent))
from round025.build import edit,hashes,seal
PIN='4c25f98e68dcea8541d39d945cd259208ad9d27f935394ccc6cc0ce3a63f098a'
PARENT=ROOT/'local/round049/player-cc01b511a8f3.zip'
WORK=ROOT/'local/round050'

def stage(player):
    if sha256(PARENT.read_bytes()).hexdigest()!=PIN:raise ValueError('Unrecognized R049')
    with zipfile.ZipFile(PARENT) as z:
        files=json.loads(z.read('r049/manifest.json'))['files']
        z.extractall(player,sorted(files))
    if hashes(player)!=files:raise ValueError('Parent failed verification')
    reader=player/'reader.py'
    edit(reader,'ContinuoNet R049','ContinuoNet R050')
    edit(reader,'def round049(','def round050(')
    edit(reader,'round048 = round049','round048 = round049 = round050')
    edit(reader,'verified49 = verified48','verified50 = verified49 = verified48')
    edit(reader,"model='R049'","model='R050'")
    stroke=player/'r024/strokes/strokes24.py'
    edit(stroke,"trace['model']!='R049'","trace['model']!='R050'")
    edit(stroke,'untreated R049 reference','untreated R050 reference')
    (player/'r050').mkdir()
    shutil.copyfile(HERE/'style50.py',player/'r050/style50.py')
    pulse=player/'r033/pulse33.py'
    edit(pulse,'ciacona chacone','ciacona chacone chacona')
    edit(pulse,'passacaille passacalio','passacaille passacalio pasacalle')
    edit(reader,'import priority\n','import priority\nfrom r050 import style50\n')
    edit(reader,'    dance,other=music33.select','    style=style50.canonical(style)\n    dance,other=music33.select')
    edit(player/'priority.py','    n=name.casefold()',"""    from r050 import style50
    n=style50.canonical(name).casefold()
    if n in style50.TITLES.values():return n""")
    edit(player/'legacy06.py',"'air','chaconne','sicilienne')","'air','chaconne','passacaille','sicilienne')")

if __name__=='__main__':print(seal(stage,WORK,PIN,'050'))
