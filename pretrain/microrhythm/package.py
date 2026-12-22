"""Build and smoke-test an inference-only, locally held archive."""
from hashlib import sha256
from pathlib import Path
import json
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED

from build import RUN, ENGINE, HERE, ROOT, COMMIT

DATA = ROOT/'local/micro-data'
ARCHIVE = RUN/'Continuo-MR01-Study.zip'


def package():
    assert (RUN/'timing.json').read_bytes()==(ENGINE/'timing.json').read_bytes()
    docs = ['README.md','SURVEY.md','PLAN.md','INFERENCE.md','moelants.csv']
    receipts = ['results.json','checks.json']
    # Keep collection attribution and source references. Omit local paths and raw events.
    index = json.loads((DATA/'scan-sources.json').read_text())
    ledger = {k:{field:row[field] for field in ('player','composer','work','album','license',
              'license_url','url','download','sha256','split','candidate_count','core_count') if field in row}
              for k,row in index.items()}
    with ZipFile(ARCHIVE,'w',ZIP_DEFLATED,compresslevel=8) as z:
        for p in sorted(ENGINE.rglob('*')):
            if not p.is_file() or '__pycache__' in p.parts:
                continue
            assert not p.is_symlink() and p.suffix not in {'.mid','.flac','.wav','.mp3','.zip','.ogg','.pdf'}
            z.write(p,Path('player')/p.relative_to(ENGINE))
        for name in docs:
            z.write(HERE/name,'pretrain/microrhythm/'+name)
        for name in receipts:
            z.write(RUN/name,'evidence/'+name)
        z.writestr('evidence/recordings.json',json.dumps(ledger,ensure_ascii=False,indent=1))
        z.writestr('README.md', '''# Continuo MR01 · experimental timing

Start with [player instructions](player/RUN-MR01.md). The baseline is the default.
[Study results](pretrain/microrhythm/README.md) and [source survey](pretrain/microrhythm/SURVEY.md)
describe the fit and its limits. Retain [existing notices](player/SOURCES.md) and
[recording credits](evidence/recordings.json). The reproduction scripts, local files
and audio mentioned in the study reside in the training checkout. This package is
for offline MIDI inference only. No promotion or public distribution is implied.
''')
    results = dict(reference=COMMIT,archive=ARCHIVE.name,sha256=sha256(ARCHIVE.read_bytes()).hexdigest(),checks={})
    probe = '''
import hashlib,json,sys
from pathlib import Path
import adapter, assess10, keyaudit, reader, substitution15
config,arm = json.loads(sys.argv[1]),sys.argv[2]
adapter.ARM=arm
piece=reader.chains(**config)
midi=assess10.encode(piece)
notes,tm,q=keyaudit.decode(midi)
assert keyaudit.scan(notes,tm,q)['passed']
assert substitution15.verify(notes,tm,q,piece['fingering']['assignments'])
assert Path(adapter.__file__).resolve().parent==Path.cwd()
print(hashlib.sha256(midi).hexdigest())
'''
    with TemporaryDirectory(dir=RUN) as tmp, ZipFile(ARCHIVE) as z:
        assert z.testzip() is None
        z.extractall(tmp)
        cwd=Path(tmp)/'player'
        for arm in ['baseline','pairs','ornaments']:
            files=json.loads((RUN/arm/'checks.json').read_text())
            for case in ['ground-122201','short-122203']:
                row=files[case]
                got=subprocess.check_output([sys.executable,'-B','-E','-s','-c',probe,
                   json.dumps(row['config']),arm],cwd=cwd,text=True).strip()
                assert got==row['sha256'],(case,arm,got)
                results['checks'][arm+'/'+case]=got
                print(arm,case,got,flush=True)
    (RUN/'package.json').write_text(json.dumps(results,indent=2)+'\n')


if __name__=='__main__':
    package()
