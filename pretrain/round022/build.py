"""Pack the native R022 study without writing to the parent, the site, or any training inputs."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PARENT = ROOT / 'local/pretrain/round-021/trial'
STORE = ROOT / 'local/round022'
SOURCES = ('runtime.py','travel.py','movement/movement22.py','movement/weights/recent.npz',
           'movement/weights/current.int8.npz','cadence/__init__.py','cadence/policy.py',
           'cadence/worker.py','cadence/weights.json','gesture/gesture22.py','gesture/gesture22.json')
ENTRY = '''

def round022(text, bass=None, *, study=None, **options):
    """Private native R022. Use this entry only with the packaged MR06 worker."""
    return continuo(text, bass, placement="free", round022={} if study is None else study, **options)


def verified22(p):
    import hashlib, assess10
    output = assess10.encode(p)
    if hashlib.sha256(output).hexdigest() != p["round022"]["sha256"]:
        raise ValueError("Performance changed after R022 validation")
    return output
'''


def hashes(root):
    return {p.relative_to(root).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob('*')) if p.is_file() and '__pycache__' not in p.parts}


def fingerprint(files):
    return hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()


def build(out, meter=True):
    if any(p.is_symlink() for p in PARENT.rglob('*')):
        raise ValueError('Expected a self-contained R021 trial')
    shutil.copytree(PARENT, out, ignore=shutil.ignore_patterns('__pycache__','.*','*.pyc'))
    original = hashes(out)
    if (original['reader.py'] != '62760b032a7a9fb6d0d58dc0d9cd0cbce1c76de693fe1ae43525e929323aa3d2'
        or original['mr06/perform.py'] != 'df8909b4e6e4993d796b03ef832d9a6cf1eede21b7ec9ca893b04fb2631a6451'):
        raise ValueError('Unrecognized native parent')
    for name in SOURCES + (('meter/meter22.py',) if meter else ()):
        target = out/'r022'/name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(HERE/name, target)
    worker = out/'mr06/perform.py'
    src = worker.read_text().replace('performance=respond(job)',
              'from r022.runtime import handle\n        performance=handle(job, respond)')
    worker.write_text(src)
    with (out/'reader.py').open('a') as f:
        f.write(ENTRY)
    files = hashes(out)
    manifest = dict(name='ContinuoNet R022', status='research', entry='reader.round022',
                    parent=fingerprint(original), sha256=fingerprint(files), files=files)
    (out/'r022/manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
    return manifest


def package(meter=True):
    STORE.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=STORE) as tmp:
        tmp = Path(tmp)
        contents = tmp/'player'
        info = build(contents, meter)
        target = STORE / ('player-' + info['sha256'][:12])
        if not target.exists():
            contents.rename(target)
        if hashes(target) != {**info['files'], 'r022/manifest.json':
                              hashlib.sha256((json.dumps(info, indent=2)+'\n').encode()).hexdigest()}:
            raise ValueError('Existing checkpoint differs from build')
        with zipfile.ZipFile(tmp/'study.zip','w') as z:
            for name in hashes(target):
                z.writestr(zipfile.ZipInfo(name), (target/name).read_bytes(), zipfile.ZIP_DEFLATED)
        (tmp/'study.zip').replace(target.with_suffix('.zip'))
    return target


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--without-meter', action='store_true')
    print(package(not parser.parse_args().without_meter))
