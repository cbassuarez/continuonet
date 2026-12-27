"""Install the trained hand scorer in the ordinary reader, before hand commitment."""
from pathlib import Path
from hashlib import sha256
import sys,json,shutil,zipfile
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE.parent))
from round025.build import edit,hashes,seal
PIN='15caaca97244f158b611135b8696e0b0d29934012b5eef3ea75dd7070da0b1b9'
PARENT=ROOT/'local/round044/player-c54b40fc27ad.zip'
WORK=ROOT/'local/round045'

def stage(player):
    if sha256(PARENT.read_bytes()).hexdigest()!=PIN:raise ValueError('Unrecognized R044')
    with zipfile.ZipFile(PARENT) as z:
        files=json.loads(z.read('r044/manifest.json'))['files']
        z.extractall(player,sorted(files))
    if hashes(player)!=files:raise ValueError('Parent failed verification')
    folder=player/'r045'
    folder.mkdir()
    training=json.loads((HERE/'learn/metrics.json').read_bytes())
    assert training['eligible'] and training['file']['sha256']==sha256((HERE/'hand45.json').read_bytes()).hexdigest()
    assert training['features']==sha256((HERE/'fingers45.py').read_bytes()).hexdigest()
    for name in ('turn45.py','fingers45.py','hand45.json'):
        shutil.copyfile(HERE/name,folder/name)
    reader=player/'reader.py'
    edit(reader,'ContinuoNet R044','ContinuoNet R045')
    edit(reader,'def round044(','def round045(')
    edit(reader,'round043 = round044','round043 = round044 = round045')
    edit(reader,'verified44 = verified43','verified45 = verified44 = verified43')
    edit(reader,"model='R044'","model='R045'")
    edit(reader,'                    draft=p','''                    from r045 import turn45
                    turn45.observe(p)
                    draft=p''')
    edit(player/'r041/listen41.py',"if row.get('type')!='return40':","if row.get('type') not in ('return40','turn45'):")
    stroke=player/'r024/strokes/strokes24.py'
    edit(stroke,"trace['model']!='R044'","trace['model']!='R045'")
    edit(stroke,'untreated R044 reference','untreated R045 reference')
    join=player/'r029/join29.py'
    edit(join,"                first=read(*args,**kw)",'''                from r045 import turn45
                with turn45.capture(whole) as drafts:
                    first=read(*args,**kw)''')
    edit(join,"                if standalone and not rehearse:",'''                if whole and required and drafts and not rehearse and first['round024'].get('ground28',{}).get('selected'):
                    first=turn45.plan(drafts[0],first)
                    base=first['round024']['sha256']
                if standalone and not rehearse:''')
    edit(join,"                    if outcome['pause_ms'] and projection is None:",'''                    if rehearse:
                        decorated=turn45.plan(first,p)
                        if decorated is not p:
                            try:
                                verified=judge(decorated,continuation,state,projection)
                                check=rehearse43.compare(first,decorated,required,pinned)
                                require(not back44.lost(decorated,wanted),'Lost direction')
                            except (ValueError,AssertionError):
                                pass
                            else:
                                p,outcome,flags=decorated,verified,check
                    if outcome['pause_ms'] and projection is None:''')

if __name__=='__main__':print(seal(stage,WORK,PIN,'045'))
