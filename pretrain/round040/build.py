"""Inject before physical keyboard commitment in the same native reader."""
from pathlib import Path
from hashlib import sha256
import sys,json,shutil,zipfile
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE.parent))
from round025.build import edit,hashes,seal
PIN='c62a35688a04e33beefb675fbd6d6a41ca64986f73c839c4e99ca72a4f4947e7'
PARENT=ROOT/'local/round039/player-4229d35dfbfe.zip'
WORK=ROOT/'local/round040'

def stage(player):
    if sha256(PARENT.read_bytes()).hexdigest()!=PIN:raise ValueError('Unrecognized R039')
    with zipfile.ZipFile(PARENT) as z:
        files=json.loads(z.read('r039/manifest.json'))['files']
        z.extractall(player,sorted(files))
    if hashes(player)!=files:raise ValueError('Parent failed verification')
    folder=player/'r040'
    folder.mkdir()
    shutil.copyfile(HERE/'return40.py',folder/'return40.py')
    reader=player/'reader.py'
    edit(reader,'ContinuoNet R039','ContinuoNet R040')
    edit(reader,'def round039(','def round040(')
    edit(reader,'round038 = round039','round038 = round039 = round040')
    edit(reader,'verified39 = verified38','verified40 = verified39 = verified38')
    edit(reader,"model='R039'","model='R040'")
    edit(reader,'                    p=ground28.plan(p,packet,respond)','''                    draft=p
                    p=ground28.plan(p,packet,respond)''')
    edit(reader,'                    p=adjusted','''                    p=adjusted
                if not marked and not dance:
                    from r040 import return40
                    p=return40.plan(draft,p,packet,respond)''')
    edit(player/'play.py','        kb.commit(execute25.respond(kb.right,i,projected,quiet or probe),i,end)',
        '''        from r040 import return40
        projected=execute25.respond(kb.right,i,projected,quiet or probe)
        kb.commit(return40.project(kb.right,i,projected),i,end)''')
    # None is the normal performance. False and True are both explicit R038 studies.
    edit(player/'r038/answer38.py','ContextVar("restore38", default=False)','ContextVar("restore38", default=None)')
    edit(player/'r024/ledger24.py',"'events','temperament','mr06','trajectory')",
         "'events','temperament','mr06','trajectory','mr09','cadence_pairs')")
    stroke=player/'r024/strokes/strokes24.py'
    edit(stroke,"trace['model']!='R039'","trace['model']!='R040'")
    edit(stroke,'untreated R039 reference','untreated R040 reference')

if __name__=='__main__':print(seal(stage,WORK,PIN,'040'))
