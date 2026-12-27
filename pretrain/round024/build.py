"""Package a pinned R023 graph, one memory intervention and an on-demand performance record."""
from pathlib import Path
import hashlib
import json
import shutil
import sys
import tempfile
import zipfile
import argparse
import subprocess
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from round023.build import fingerprint, hashes, edit

OUT=HERE.parents[1]/'local/round024'
ARCHIVE=OUT.parent/'round023/player-50e43788b5e3.zip'
PIN='716a9f3652bb97977a10d01b4540038c418a8b127e1dbacf40d9d0ac4cb247ac'
BASE_MODULES=('ledger24.py','memory24.py','fixed24.py','physical/physical24.py','voices/voices24.py','recall/recall24.py')
MODULES=BASE_MODULES+(
         'strokes/strokes24.py','strokes/normalize24.py','bank/turn24.py','arrival24.py','phrasing24.py','join/join24.py',
         'join/join24.json','closing/closing24.py','closing/clock.json')


def stage(player,study_base=False):
    if hashlib.sha256(ARCHIVE.read_bytes()).hexdigest()!=PIN:
        raise ValueError('Unexpected R023 parent')
    with zipfile.ZipFile(ARCHIVE) as z:
        names=set(z.namelist())
        names.remove('r023/manifest.json')
        z.extractall(player,sorted(names))
    shutil.copyfile(HERE/'entry24.py',player/'reader.py')
    for name in (BASE_MODULES if study_base else MODULES):
        target=player/'r024'/name
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(HERE/name,target)
    if study_base:
        # Reproduce the frozen, pre-integration control for the independent studies.
        subprocess.run(['patch','-s','-p1','-i',str(HERE/'study-base.diff')],cwd=player,check=True)
    else:
        # Carry S01's original safety rules and sign features into the only archive.
        out=player/'r024/bank'
        old=HERE.parent/'specials'
        shutil.copyfile(old/'left/policy.py',out/'policy.py')
        shutil.copyfile(old/'returns.json',out/'returns.json')
        source=(old/'bass_turn.py').read_text()
        safety=source[source.index('@lru_cache(1)'):source.index('def propose(')]
        (out/'safe24.py').write_text('from functools import lru_cache\nfrom pathlib import Path\nimport json, poly10\nQ=960\n'+safety)
        weights=json.loads((HERE/'bank/weights.json').read_bytes())
        for rank in ('lower','transfer','lower_clock'):
            (out/(rank+'.json')).write_text(json.dumps(weights[rank],separators=(',',':'))+'\n')
    edit(player/'voice15.py', '        super().hear(i)', '''        from r024.recall.recall24 import observe
        observe(self,i)
        super().hear(i)''')
    # Verify the actual offered hand, including every finger already committed.
    # Perform the guard before deduplication or sampling among surviving moves.
    edit(player/'r022/runtime.py', '    offers = {}', '''    from r024.physical.physical24 import analyze
    from r024.fixed24 import examine
    import keyaudit, legacy06
    def hand(reading):
        return analyze(reading,keyaudit.decode(legacy06.encode(reading)),clauses=(event,))
    source=hand(base)
    offers = {}''')
    edit(player/'r022/runtime.py', """            data['attempts'][arm] = dict(row, sha256=p['mr06']['sha256'])""",
         """            p,check=examine(base,source,p,event)
            data['attempts'][arm] = dict(row, sha256=p['mr06']['sha256'],guard=check)
            if not check['passed']:
                data['attempts'][arm]['declined']=' / '.join(check['errors'])
                continue""")
    return hashes(player)


def build(study_base=False):
    OUT.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=OUT) as work:
        tmp=Path(work)
        path=tmp/'player'
        files=stage(path,study_base)
        meta=dict(name='ContinuoNet R024',status='research',entry='reader.round024',
                  parent_zip=PIN,sha256=fingerprint(files),files=files)
        (path/'r024/manifest.json').write_text(json.dumps(meta,indent=2)+'\n')
        target=OUT/('player-'+meta['sha256'][:12])
        contents=hashes(path)
        if not target.exists():
            path.rename(target)
        if hashes(target)!=contents:
            raise ValueError('Existing package differs from source')
        with zipfile.ZipFile(tmp/'trial.zip','w') as out:
            for name in contents:
                out.writestr(zipfile.ZipInfo(name),(target/name).read_bytes(),zipfile.ZIP_DEFLATED)
        if study_base and hashlib.sha256((tmp/'trial.zip').read_bytes()).hexdigest()!=(
                'b5a6b6a71ad13151fe5ad508c696115d07734586afaaee8a11396ccd967117c7'):
            raise ValueError('Unexpected historical study base')
        (tmp/'trial.zip').replace(target.with_suffix('.zip'))
        return target


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--study-base',action='store_true',help='Reproduce frozen R024 study inputs')
    print(build(parser.parse_args().study_base))
