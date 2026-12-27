"""Build a single-process inference package from the sealed R022 tree. Keep all sources intact."""
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT/'local/round023'
PARENT = ROOT/'local/round022/player-a950d858826f'
PIN = 'a950d858826f26e7272c2fe4b0a68cc2a1a7053ff9b5de0e6b15cf3c61e2396d'
OBSOLETE = {'check_answers.py', 'check_chains.py', 'check_reader.py', 'check_reentry.py',
            'check_schulenberg.py', 'check_sustain.py', 'listen06.py'}


def hashes(root):
    return {p.relative_to(root).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob('*')) if p.is_file() and '__pycache__' not in p.parts}


def fingerprint(files):
    return hashlib.sha256(json.dumps(files,sort_keys=True).encode()).hexdigest()


def edit(path, before, after):
    current = path.read_text()
    if current.count(before) != 1:
        raise ValueError('Unexpected source in ' + path.name)
    path.write_text(current.replace(before,after))


def stage(out):
    files = hashes(PARENT)
    del files['r022/manifest.json']
    if fingerprint(files) != PIN:
        raise ValueError('Unexpected R022 parent')
    # Flatten the single worker into the import root. This eliminates ambiguous imports
    # and the dependency on subprocesses in Pyodide. Keep attribution and model data.
    for name in files:
        if (name in ('reader.py', 'mr06/perform.py') or 'mr06/'+name in files
                or name.removeprefix('mr06/') in OBSOLETE):
            continue
        target = out/name.removeprefix('mr06/')
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(PARENT/name,target)
    (out/'r023').mkdir()
    shutil.copyfile(HERE/'reader23.py',out/'reader.py')
    for name in ('core.py', 'placement.py', 'practice/practice23.py', 'practice/practice23.json',
                 'phrases/phrases23.py'):
        dest = out/'r023'/name
        dest.parent.mkdir(exist_ok=True)
        shutil.copyfile(HERE/name,dest)
    # The archived local reader has no runtime entry here, even from the
    # private projection code. Fail explicitly on unsupported internal calls.
    edit(out/'play.py', """        if reading:
            import reader
            self.board=reader.Board(sl,src['tonic'],self.extra)
            self.path=[None]*len(sl)
            self.enter,self.leave,self.carry,self.cp=reader.empty()
        else:
            self.path=dc.grip_path(sl,src['tonic'],seed,self.extra,self.graph)
            self.enter,self.leave,self.carry,self.cp=protect(sl,self.path)""",
         """        if reading:
            raise ValueError('Use the R023 guarded performance')
        self.path=dc.grip_path(sl,src['tonic'],seed,self.extra,self.graph)
        self.enter,self.leave,self.carry,self.cp=protect(sl,self.path)""")
    edit(out/'play.py', """    if getattr(env,'reading',False):
        import reader
        env.enter,env.leave,env.carry,env.cp=reader.empty()
    else:env.enter,env.leave,env.carry,env.cp=protect(env.sl,env.path)""",
         "    env.enter,env.leave,env.carry,env.cp=protect(env.sl,env.path)")
    edit(out/'play.py', """                if env.reading:
                    import reader
                    cls=reader.Player
                else:
                    import voice20
                    cls=voice20.Player""",
         """                import voice20
                cls=voice20.Player""")
    # An omitted figure has no free melodic strand or decorative division. The
    # hand still has to voice the figure and discharge each earlier promise.
    edit(out/'play.py', "    if quiet:line=[];mode='hold'",
         """    omitted = i in getattr(kb.right, 'omit', ())
    if omitted:
        line=[]
        if mode in ('divide','ornament'):mode='hold'
    if quiet:line=[];mode='hold'""")
    edit(out/'play.py', "is_rare=(not quiet and", "is_rare=(not omitted and not quiet and")
    edit(out/'legacy06.py', """score.get('instrument','harpsichord')!='harpsichord'
            or not score.get('guarded',True) or score.get('rh_options')):
        raise ValueError('This adapter is for guarded ornaments with the mixed continuo school')""",
        """score.get('instrument','harpsichord') not in ('organ','harpsichord')
            or not score.get('guarded',True) or set(score.get('rh_options',{}))-{'school','omit'}):
        raise ValueError('Use the guarded player with supported performance settings')""")
    edit(out/'play.py', """instrument!='harpsichord' or seconds is not None or rh_options:
            raise ValueError('Use the guarded complete MR06 harpsichord worker')""",
         """instrument not in ('harpsichord','organ') or seconds is not None or set(rh_options or {})-{'school','omit'}:
            raise ValueError('Use the complete guarded player')""")
    edit(out/'r022/cadence/worker.py', 'or env.reading or env.organ or not env.guarded:',
         'or env.reading or i in player.omit or not env.guarded:')
    edit(out/'r022/gesture/gesture22.py', "p.get('instrument') != 'harpsichord'", "p.get('instrument') not in ('organ','harpsichord')")
    edit(out/'r022/gesture/gesture22.py', 'Use guarded MR09 harpsichord', 'Use the guarded MR09 player')
    edit(out/'r022/gesture/gesture22.py', "indices,reason = _group(q,i)",
         "if i in omitted:continue\n            indices,reason = _group(q,i)")
    edit(out/'r022/gesture/gesture22.py', "seed=None, style='unspecified'):", "seed=None, style='unspecified', omitted=()):")
    edit(out/'r022/runtime.py', "mode=mode, style=request.get('genre','unspecified')",
         "mode=mode, style=request.get('genre','unspecified'), omitted=config['rh_options']['omit']")
    return hashes(out)


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=OUT) as directory:
        tmp = Path(directory)
        out = tmp/'player'
        files = stage(out)
        info = dict(name='ContinuoNet R023',status='research',parent=PIN,entry='reader.round023',
                    sha256=fingerprint(files),files=files)
        (out/'r023/manifest.json').write_text(json.dumps(info,indent=2)+'\n')
        target = OUT/('player-'+info['sha256'][:12])
        contents = hashes(out)
        if not target.exists():
            out.rename(target)
        if contents != hashes(target):
            raise ValueError('Existing R023 package differs')
        with zipfile.ZipFile(tmp/'study.zip','w') as z:
            for name in contents:
                z.writestr(zipfile.ZipInfo(name),(target/name).read_bytes(),zipfile.ZIP_DEFLATED)
        (tmp/'study.zip').replace(target.with_suffix('.zip'))
        return target


if __name__ == '__main__':
    print(build())
