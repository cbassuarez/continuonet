"""Install only in the caller's staging tree."""
from pathlib import Path
from hashlib import sha256
import shutil,sys
from zipfile import ZipFile
D=Path(__file__).resolve().parent
ROOT=D.parents[2]
LOCAL=ROOT/'local/round055/inside'
PIN='30d56747d529dde914e8a90ba550fec72773cc39eaee5a1e542b2aeefaffe119'
PLAYER=ROOT/'local/round054/player-0be3c97ec64a'
digest=lambda p:sha256(p.read_bytes()).hexdigest()

def apply(player,edit):
    target=player/'r055'
    target.mkdir(exist_ok=True)
    shutil.copyfile(D/'inside55.py',target/'inside55.py')
    f=player/'r028/ground28.py'
    edit(f,"    found={}\n    for i,(a,b)", "    from r055 import inside55\n    found={}\n    for i,(a,b)")
    edit(f,"        if (b['local']<=0 or (i+2<len(slots) and slots[i+2]['local']!=0)",
         """        inline=i+2<len(slots) and slots[i+2]['local']!=0
        if (b['local']<=0 or (inline and (p.get('bass_inferred') or not inside55.closes(p['key'],slots,i)))""")
    edit(f,"        row=policy.target(p['key'],a,b,True,marks.get(b['event']))",
         """        # A completed reference, bypass or explicit pass deliberately
        # lacks the new boundary. A later hand export cannot reinstate it.
        if inline and 'round024' in p and not any(
                r['slot']==i for r in p['round024']['details'].get('approaches',())):
            continue
        row=policy.target(p['key'],a,b,True,marks.get(b['event']))""")
    edit(f,"        kind=('terminal' if i+2==len(slots) else","        kind=('before-tonic' if inline else 'terminal' if i+2==len(slots) else")

    edit(f,"    slots=decisions.written(cfg['text'],key,quarters,cfg.get('bass'),cfg.get('passes',1),cfg.get('finish'))[1]",
         "    score,slots,*_=decisions.written(cfg['text'],key,quarters,cfg.get('bass'),cfg.get('passes',1),cfg.get('finish'))")
    edit(f,"    required=written(dict(structure=[vars(s) for s in slots],key=key),marks)",
         "    required=written(dict(structure=[vars(s) for s in slots],key=key,bass_inferred=score['inferred']),marks)")
    edit(f,"def prove(base,trial,start,omit,*,extension=None):",
         """def prove(base,trial,start,omit,*,extension=None):
    from r046 import lead46
    if any(row['clause']=='before-tonic' for row in written(base,{}).values()):
        lead46.check(base,trial)""")

def edit(path,old,new):
    text=path.read_text()
    assert text.count(old)==1
    path.write_text(text.replace(old,new))

def check():
    archive=PLAYER.with_suffix('.zip')
    assert digest(archive)==PIN
    with ZipFile(archive) as z:
        for f in z.namelist():
            if not f.endswith('/'):assert (PLAYER/f).read_bytes()==z.read(f)

if __name__=='__main__':
    check()
    private=LOCAL/'final'
    with ZipFile(PLAYER.with_suffix('.zip')) as archive:archive.extractall(private)
    apply(private,edit)
    print(digest(private/'r028/ground28.py'),digest(private/'r055/inside55.py'))
