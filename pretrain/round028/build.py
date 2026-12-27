"""Install the statement preparation inside the existing guarded reader."""
from hashlib import sha256
import json,shutil,sys,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE.parent))
from round025.build import edit,hashes,seal

PIN='9f2c581ae0e68ecce663f3526b4de8fd3a4e3f7923a58c6024c1c43ef0856516'
PARENT=ROOT/'local/round027/player-649a11f52f6e.zip'


def stage(player):
    if sha256(PARENT.read_bytes()).hexdigest()!=PIN:
        raise ValueError('Unrecognized R027 archive')
    with zipfile.ZipFile(PARENT) as z:
        files=json.loads(z.read('r027/manifest.json'))['files']
        z.extractall(player,sorted(files))
    if hashes(player)!=files:
        raise ValueError('R027 contents changed')
    target=player/'r028'
    target.mkdir()
    shutil.copyfile(HERE/'ground28.py',target/'ground28.py')
    source=HERE/'hand/hand28.py'
    if sha256(source.read_bytes()).hexdigest()!=json.loads((HERE/'hand/frozen.json').read_bytes())['files']['hand28.py']:
        raise ValueError('Hand search changed')
    (target/'hand').mkdir()
    shutil.copyfile(source,target/'hand/hand28.py')
    reader=player/'reader.py'
    edit(reader,'ContinuoNet R027','ContinuoNet R028')
    edit(reader,'def round027(','def round028(')
    edit(reader,'round026 = round027','round026 = round027 = round028')
    edit(reader,'verified27 = verified26','verified28 = verified27 = verified26')
    edit(reader,"model='R027'","model='R028'")
    edit(reader,'            p,packet = initial(packet,respond)',"""            independent=anticipate and not breath and all(x is None for x in
                (remember,stroke,pince,opening,upper,repeat))
            try:
                p,packet = initial(packet,respond)
            except ValueError as failure:
                if not independent or marked:
                    raise
                from r028 import ground28
                recovery=ground28.recover(packet,respond,failure)
                if not recovery:
                    raise
                p,packet=recovery""")
    edit(reader,'                if breath:' ,"""                if independent and not marked:
                    from r028 import ground28
                    p=ground28.plan(p,packet,respond)
                if breath:""")
    edit(reader,"    if withdrawn:", """    withdrawn=tuple(withdrawn)+tuple(p['round022'].get('ground28',{}).get('suppressed',()))
    if withdrawn:""")
    edit(reader,"                plans[0]['baseline_changed']=changed","""                plans[0]['baseline_changed']=changed
            if independent and study is None:
                from r028.hand import hand28
                adjusted=hand28.plan(p,packet,respond,clauses=marked,allow_wait=False)
                cut=p['round022'].get('ground28',{}).get('start',0)
                if adjusted is not p and all(a>=cut for a,_,_ in adjusted['round022']['hand28']['edits']):
                    p=adjusted""")
    strokes=player/'r024/strokes/strokes24.py'
    edit(strokes,"trace['model']!='R027'","trace['model']!='R028'")
    edit(strokes,'untreated R027 reference','untreated R028 reference')


def build():
    return seal(stage,ROOT/'local/round028',PIN,'028')


if __name__=='__main__':
    print(build())
