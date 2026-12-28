"""Differential test on the pinned R165 parent, without writing in the checkout.

    .venv/bin/python -IB release/test_compact.py \
        --pyodide local/checkpoint/runtime/v314.0.8

Use --archive to specify the R165 ZIP and --scratch to choose a temporary root.
The optional WebAssembly test uses Node and an already downloaded local runtime.
"""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import compact

ARCHIVE = HERE.parent / 'local/round165/player-87834deebbb4.zip'
PIN = '148e2c6cee226f148d0ed897449a0a308776179058c7251424d779447c817c7e'

# The same probes run in an independent process for each package and engine.
CHECK = """
import hashlib, json, os, sys
sys.path.insert(0, os.getcwd())
import reader, reinforce
from r024.ledger24 import fingerprint
digest = lambda data: hashlib.sha256(data).hexdigest()
results = []
for text, key, seed, instrument in [
    ('C3*3 | A2*3 | B2:6*3 | C3*3', 'C', 9841, 'harpsichord'),
    ('D3*3 | F3:6*3 | G3*3 | A2:#*3 | D3*3', 'Dm', 391, 'organ'),
    ('F3*3 | D3*3 | G3*3 | C3*3 | F3*3', 'F', 2454, 'harpsichord'),
]:
    for s in (seed, seed + 1):
        p = reader.chains(text=text, key=key, seed=s, meter=3,
                          bpm=83, passes=1, instrument=instrument)
        results.append(dict(seed=s, actions=len(p['actions']), midi=digest(reader.verified24(p)),
                            evidence=p['round024']['evidence'], hands=fingerprint(p['fingering']),
                            keys=fingerprint(p['actions']), registration=fingerprint(p['registration'])))
frequency = [digest(x.tobytes()) for x in reinforce.reference()]
receipt = json.dumps(dict(requests=results, reference=frequency))
"""

NODE = """
import { readFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
const [runtime, archive] = process.argv.slice(1);
globalThis.fetch = async () => { throw new Error('Offline test'); };
const {loadPyodide} = await import(pathToFileURL(runtime + '/pyodide.mjs'));
const py = await loadPyodide({indexURL:runtime + '/', stdout:()=>{}});
await py.loadPackage('numpy', {messageCallback:()=>{}});
py.unpackArchive(Uint8Array.from(readFileSync(archive)).buffer, 'zip', {extractDir:'/player'});
py.runPython("import os; os.chdir('/player')");
console.log(py.runPython(readFileSync(0, 'utf8') + '\\nreceipt'));
"""


def run(folder, archive, runtime=None):
    env = dict(os.environ, OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1',
               VECLIB_MAXIMUM_THREADS='1', MKL_NUM_THREADS='1', UV_THREADPOOL_SIZE='1')
    if runtime:
        command = ['node', '--v8-pool-size=1', '--input-type=module', '-e', NODE, runtime, archive]
    else:
        command = [sys.executable, '-IB', '-c', CHECK + '\nprint(receipt)']
    output = subprocess.check_output(command, input=CHECK, text=True, cwd=folder, env=env, timeout=120)
    return json.loads(output.splitlines()[-1])


def reject(folder):
    try:
        compact.install(folder)
    except ValueError:
        return
    raise AssertionError('Unexpectedly accepted an invalid staging directory')


def differential(archive, scratch, runtime):
    if not __debug__:
        raise RuntimeError('Run with assertions enabled')
    archive = archive.resolve()
    assert sha256(archive.read_bytes()).hexdigest() == PIN
    if runtime:
        runtime = runtime.resolve()
        assert (runtime / 'pyodide.mjs').is_file() and list(runtime.glob('numpy-*.whl'))
    with TemporaryDirectory(dir=scratch) as tmp:
        base, stage, other = (Path(tmp).resolve() / p for p in ('base', 'stage', 'other'))
        with ZipFile(archive) as parent:
            manifest = json.loads(parent.read('r165/manifest.json'))
            parent.extractall(base)
            for folder in (stage, other):
                parent.extractall(folder, manifest['files'])
        reject(base)  # Never modify a sealed checkpoint.
        raw = (base / 'models/touches.json').read_bytes()
        source = other / 'models/touches.json'
        source.write_bytes(raw + b'\n')
        reject(other)  # Semantic equality alone does not prove byte equivalence.
        assert not (other / 'models/touches.npz').exists()
        source.unlink()
        source.symlink_to(base / 'models/touches.json')
        reject(other)
        source.unlink()
        source.write_bytes(raw)
        unknown = other / 'unexpected.py'
        unknown.write_text("open('models/touches.json')")
        reject(other)
        unknown.unlink()

        info = compact.install(stage)
        assert compact.install(other) == info
        reject(stage)
        assert info['source_sha256'] == manifest['files']['models/touches.json']
        assert not (stage / 'models/touches.json').exists()
        assert (base / 'models/touches.json').read_bytes() == raw
        changes = {'play.py', 'motion.py', 'reinforce.py', 'trajectories.py', 'models/touches.json'}
        for name, digest in manifest['files'].items():
            if name not in changes:
                assert sha256((stage / name).read_bytes()).hexdigest() == digest, name
        for name in ('play.py', 'motion.py', 'reinforce.py'):
            assert 'touch_rows()' in (stage / name).read_text()
        assert '.write_text(' not in (stage / 'motion.py').read_text()
        assert 'np.savez(' not in (stage / 'reinforce.py').read_text()
        assert '.write_text(' not in (stage / 'trajectories.py').read_text()

        # A temporary payload ZIP is needed only for unpackArchive and a size comparison.
        candidate = base.parent / 'test.zip'
        with ZipFile(candidate, 'w', ZIP_DEFLATED) as output:
            for path in sorted(p for p in stage.rglob('*') if p.is_file()):
                output.write(path, path.relative_to(stage))
        with ZipFile(candidate) as zipped, ZipFile(archive) as parent:
            payload = sum(p.compress_size for p in parent.infolist() if p.filename in manifest['files'])
            info['deflated_payload_bytes_saved'] = payload - sum(p.compress_size for p in zipped.infolist())
            info['bank_deflated'] = zipped.getinfo('models/touches.npz').compress_size
        engines = {'native': None}
        if runtime:
            engines['pyodide'] = runtime
        receipt = {'parent': PIN, 'bank': info}
        for name, engine in engines.items():
            before = run(base, archive, engine)
            after = run(stage, candidate, engine)
            assert before == after, f'{name} differential failed'
            receipt[name] = dict(identical=True, **after)
        if runtime:
            pairs = list(zip(receipt['native']['requests'], receipt['pyodide']['requests'], strict=True))
            receipt['cross_engine_matches'] = {k: sum(a[k] == b[k] for a, b in pairs)
                                                for k in ('midi', 'hands', 'keys', 'registration', 'evidence')}
        assert sha256(archive.read_bytes()).hexdigest() == PIN
        print(json.dumps(receipt, indent=2))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--archive', type=Path, default=ARCHIVE)
    cli.add_argument('--scratch', type=Path)
    cli.add_argument('--pyodide', type=Path)
    args = cli.parse_args()
    differential(args.archive, args.scratch, args.pyodide)
