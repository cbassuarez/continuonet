"""Put the two optional gestures after the same ordinary reading."""
from pathlib import Path
from hashlib import sha256
from textwrap import indent,dedent
import sys,json,zipfile,shutil
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE.parent))
from round025.build import edit,hashes,seal
PIN='53ebd8ff0e2aafb848766c80aea5bb39f00d28154140f20982894d83f0e4e8f7'
PARENT=ROOT/'local/round047/player-03ffe500868c.zip'
WORK=ROOT/'local/round048'


def stage(player):
    if sha256(PARENT.read_bytes()).hexdigest()!=PIN:raise ValueError('Unrecognized R047')
    with zipfile.ZipFile(PARENT) as z:
        files=json.loads(z.read('r047/manifest.json'))['files']
        z.extractall(player,sorted(files))
    if hashes(player)!=files:raise ValueError('Parent failed verification')
    reader=player/'reader.py'
    edit(reader,'ContinuoNet R047','ContinuoNet R048')
    edit(reader,'def round047(','def round048(')
    edit(reader,'round046 = round047','round046 = round047 = round048')
    edit(reader,'verified47 = verified46','verified48 = verified47 = verified46')
    edit(reader,"model='R047'","model='R048'")
    (player/'r048').mkdir()
    shutil.copyfile(HERE/'upper48.py',player/'r048/upper48.py')
    # Use the existing outer call so the ordinary path runs exactly once.
    bass=player/'r047/bass47.py'
    edit(bass,"""            if choice is None or not rehearse43.ordinary(dict(kw,pince=None,projection=None)):
                return read(*args,**kw)""","""            upper=kw.get('stroke')
            if (upper is None)==(choice is None):
                return read(*args,**kw)
            plain=dict(kw,pince=None,stroke=None)
            if not rehearse43.ordinary(dict(plain,projection=None)):
                return read(*args,**kw)""")
    edit(bass,'base=read(*args,**dict(kw,pince=None))','base=read(*args,**plain)')
    edit(bass,'                    q=turn24.apply(base,**choice)',"""                    if upper is not None:
                        from r048 import upper48
                        return upper48.offer(base,upper,request,projection)
                    q=turn24.apply(base,**choice)""")
    stroke=player/'r024/strokes/strokes24.py'
    edit(stroke,"trace['model']!='R047'","trace['model']!='R048'")
    edit(stroke,'untreated R047 reference','untreated R048 reference')
    edit(stroke,'    if mode not in MODES:',"""    return guarded(p,None,None,mode,event=event)


def guarded(p,allowed,check,/,mode='off',*,event=None):
    if mode not in MODES:""")
    edit(stroke,'                q = _try(p,mode,i,decoded,old,log)',"""                if allowed:
                    allowed(s['event'])
                q = _try(p,mode,i,decoded,old,log)
                if check:
                    check(q)""")
    measured=player/'r030/measured30.py'
    src=measured.read_text()
    chunk=src[src.index('                history=(prior+remember(p))'):src.index('                if report is not None:')]
    edit(measured,chunk,'                commit(p,prior)\n')
    edit(measured,'def carry(lock):',"""def commit(p,prior):
    hand=p['round024']['join29']
"""+indent(dedent(chunk),'    ')+'\n\ndef carry(lock):')

if __name__=='__main__':print(seal(stage,WORK,PIN,'048'))
