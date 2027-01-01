"""Build the R183 packaging update from the exact 1.0.0 bytes, without importing them."""
import argparse
import ast
from io import BytesIO
import json
from pathlib import Path
import sys
import tempfile
from zipfile import ZipFile

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build
from build import require, serve
from versions import RELEASES

# These modules mixed playback with recording, sample conversion or training.
# Retain complete definitions verbatim, including decorators, in source order.
RUNTIME = {
    'acoustics11.py': ('"""Registration of performed keys."""', 'registered'),
    'record.py': ('''"""Tempo map and MIDI encoding."""
import struct
import numpy as np
from midi import vlq''', 'PPQ clock midi'),
    'instrument/render.py': ('''"""Quarter-comma meantone for the reader."""
import numpy as np''', 'A4 FIFTH_INDEX NAMES TEMPER target tuning'),
    'beats14.py': ('''import json, math
from functools import lru_cache
import numpy as np
import feather13''', 'design predict model pool sample'),
    'beats15.py': ('''import json, math
from functools import lru_cache
from pathlib import Path
import numpy as np
import beats14, feather13''', 'read model15 pool sample'),
    'motion.py': ('''import json
from functools import lru_cache
import numpy as np''', 'goal score'),
    'longform.py': ('''import json, math
from functools import lru_cache
from pathlib import Path
import numpy as np''', 'HERE MODEL ATTACK_EPS ROLL_Q ROLL_GAP_Q ROLL_HOLD_Q AXES FEATURES FLOOR '
                        '_describe _describe_run _features _params _reward _load score'),
    'strands.py': ('''import json, math
from functools import lru_cache
from pathlib import Path
import numpy as np''', 'HERE MODEL TPQ RATES _join _model _cut _options line'),
}
OFFLINE = ('sound14.py', 'sound.py', 'mic14.py')


def definitions(source, imports, names):
    wanted = set(names.split())
    lines = source.decode().splitlines()
    chunks = [imports]
    for node in ast.parse(source).body:
        if isinstance(node, ast.FunctionDef):
            name = node.name
        elif isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
        else:
            continue
        if name in wanted:
            wanted.remove(name)
            start = min([node.lineno] + [d.lineno for d in getattr(node, 'decorator_list', [])])
            chunks.append('\n'.join(lines[start-1:node.end_lineno]))
    require(not wanted, f'Missing reader definitions {wanted}')
    return ('\n\n'.join(chunks) + '\n').encode()


def check(files):
    """Regression checks for this pinned reader. Not a sandbox for arbitrary Python."""
    forbidden = {'subprocess', 'os', 'multiprocessing', 'concurrent', 'importlib', 'runpy',
                 'pickle', 'marshal', 'ctypes', 'torch', 'socket', 'urllib', 'requests'}
    for name, source in files.items():
        if name.endswith('.npz'):
            with ZipFile(BytesIO(source)) as bank:
                require(all(n.endswith('.npy') for n in bank.namelist()), name)
            with np.load(BytesIO(source), allow_pickle=False) as arrays:
                for key in arrays.files:
                    require(not arrays[key].dtype.hasobject, (name, key))
        if not name.endswith('.py'):
            continue
        for node in ast.walk(ast.parse(source, filename=name)):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                modules = [node.module or ''] if isinstance(node, ast.ImportFrom) else [a.name for a in node.names]
                require(not {m.split('.')[0] for m in modules} & forbidden, (name, node.lineno))
            if isinstance(node, ast.Call):
                method = ast.unparse(node.func)
                require(method not in {'exec', 'eval', 'compile', '__import__'}, (name, node.lineno))
                if method == 'np.load':
                    require(any(k.arg == 'allow_pickle' and isinstance(k.value, ast.Constant)
                                and k.value.value is False for k in node.keywords), (name, node.lineno))


def patch(archive, out):
    data = archive.read_bytes()
    digest = serve.sha(data)
    require(digest == RELEASES['1.0.0'][1], 'Expected the published R183 1.0.0 archive')
    with ZipFile(BytesIO(data)) as z:
        meta = json.loads(z.read('r183/manifest.json'))
        files = {name: z.read(name) for name in meta['files']}
    require(serve.fingerprint(files) == meta['sha256'], 'Unexpected source checkpoint')
    for name in OFFLINE:
        del files[name]
    for name, spec in RUNTIME.items():
        files[name] = definitions(files[name], *spec)
    for path in ("LOCATION/'context9.npz'", "'models/update9.npz'"):
        serve.edit(files, 'choice9.py', f'np.load({path})', f'np.load({path}, allow_pickle=False)')
    files['README.md'] += (
        '\n## Release 1.0.1\n\nThis is executable Python source and NumPy data. Check the archive '
        'digest against the tagged release before importing the reader. The player omits offline '
        'audio conversion, process launchers and the external training-script loaders. '
        'The keyboard samples and audio renderer are provided by the website.\n'
    ).encode()
    require({f for f in files if f.endswith('.py')} == build.reachable(files), 'Review runtime imports')
    check(files)
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        folder = Path(tmp) / 'player'
        for name, raw in files.items():
            path = folder / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
        return build.seal(folder, out, {'after_sha256': digest}, '183')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('archive', type=Path)
    cli.add_argument('--out', type=Path, required=True)
    args = cli.parse_args()
    print(json.dumps(patch(args.archive, args.out.resolve()), indent=2))
