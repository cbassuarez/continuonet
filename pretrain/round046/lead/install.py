"""Exact source edits for a disposable player tree. Run standalone for R044 only."""
from pathlib import Path
import json,zipfile,hashlib,shutil
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
LOCAL=ROOT/'local/round046/lead'
def sha(b):return hashlib.sha256(b).hexdigest()


def apply(player,edit):
    folder=player/'r046'
    folder.mkdir(exist_ok=True)
    shutil.copyfile(HERE/'lead46.py',folder/'lead46.py')
    edit(player/'voice15.py','''    def prepare(self,i,protect):
        super().prepare(i,protect)''','''    def prepare(self,i,protect):
        self._prepare15(i,protect)
        from r046 import lead46
        lead46.prepare(self,i,protect)
    def _prepare15(self,i,protect):
        super().prepare(i,protect)''')
    reserve='            held=reserve(r.env,i,required[i],protect)'
    edit(player/'r028/ground28.py',reserve,reserve+'''
            from r046 import lead46
            lead46.short(base,r.env,i,required[i])''')
    join=player/'r029/join29.py'
    scope='                    with ExitStack() as scope:'
    edit(join,scope,scope+'''
                        if extended:scope.enter_context(lead46.retry())''')
    edit(join,'                for mode,pinned in jobs:','''                from r046 import lead46
                for mode,pinned,extended in lead46.trials(jobs,rehearse,pivots,first,required):''')
    restored="                                require(not back44.lost(p,wanted),'Changed marked direction')"
    edit(join,restored,restored+'''
                            lead46.check(first,p)''')
    log='                            slots=sorted(required),refusals=refusals,**flags)'
    edit(join,log,log+'''
                        if extended:trace['rehearsal43']['lead46']=True''')
    pin='                                             **(dict(pinned=pinned) if rehearse else {})))'
    edit(join,pin,pin+'''
                        if extended:refusals[-1]['lead46']=True''')
    if (player/'r045/turn45.py').is_file():
        again="                                require(not back44.lost(decorated,wanted),'Lost direction')"
        edit(join,again,again+'''
                                lead46.check(first,decorated)''')


def stage():
    parent=ROOT/'local/round044/player-c54b40fc27ad.zip'
    assert sha(parent.read_bytes())=='15caaca97244f158b611135b8696e0b0d29934012b5eef3ea75dd7070da0b1b9'
    src=LOCAL/('private-'+sha((HERE/'lead46.py').read_bytes()+Path(__file__).read_bytes())[:12])
    if not src.exists():
        src.mkdir(parents=True)
        with zipfile.ZipFile(parent) as z:
            files=json.loads(z.read('r044/manifest.json'))['files']
            z.extractall(src,sorted(files))
        for name,h in files.items():assert sha((src/name).read_bytes())==h
        def edit(file,old,new):
            source=file.read_text()
            assert source.count(old)==1
            file.write_text(source.replace(old,new))
        apply(src,edit)
        hashes={name:sha((src/name).read_bytes()) for name in [*files,'r046/lead46.py']}
        doc=dict(private_probe=True,files=hashes,sha256=sha(json.dumps(hashes,sort_keys=True).encode()))
        (src/'r046/manifest.json').write_text(json.dumps(doc,indent=2)+'\n')
    assert (src/'r046/lead46.py').read_bytes()==(HERE/'lead46.py').read_bytes()
    print(src)


if __name__=='__main__':stage()
