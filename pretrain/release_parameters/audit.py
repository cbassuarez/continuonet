"""Reproduce the parameter inventory from the released R183 ZIP without executing it."""
import argparse
from collections import Counter
import csv
from hashlib import sha256
from importlib.util import spec_from_file_location, module_from_spec
from io import BytesIO, StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import numpy as np

HERE = Path(__file__).resolve().parent
SHA = '83c36fb0ada0b8db32fcabeb294490c05c0130bd9c6615272fef6ae52bfca919'
GROUPS = {'base': 'Gesture, pitch and memory', 'models': 'Voice and timing', 'rounds': 'Later predictors'}
FIELDS = ('group', 'path', 'component', 'fitted', 'discarded', 'optional', 'ordinary',
          'signed8', 'binary32', 'binary64', 'decimal', 'table', 'calibration', 'evidence')


def require(test, where):
    if not test:
        raise ValueError(f'Unexpected R183 data at {where}')


def parts(root, name):
    spec = spec_from_file_location('audit_' + name, HERE / (name + '.py'))
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.audit(root)


def storage(root, row):
    """Classify by representation in the archive, before any runtime conversion."""
    p, n = row['path'], row['count']
    q = f = d = 0
    if not n:
        return (0, 0, 0, 0)
    if p.endswith('.npz'):
        with np.load(root / p, allow_pickle=False) as a:
            if p == 'models/profiles.npz':
                keys = ['center'] if row['component'] == 'Phrase profile centers' else ['logmix', 'bias']
            elif p == 'studies/repeats/tavern/context9.npz':
                keys = ['constant' if row['component'] == 'Operation-only prior' else 'live']
            elif 'movement' in p:
                keys = ['W','b']
            else:
                keys = [k for k in a.files if k != 'temperature']
            dtype, = {a[k].dtype for k in keys}
            require(dtype in ('int8','float32','float64'), p)
            q, f, d = (n if dtype == t else 0 for t in ('int8', 'float32', 'float64'))
    elif p == 'r110/pulse108.json':
        # codec99 stores four signed matrices and two raw little-endian FP32 vectors.
        weights = json.loads((root / p).read_bytes())['weights']
        f = sum(int(np.prod(w['shape'])) for w in weights.values() if 'raw' in w)
        require(f == 80, p)
        q = n - f
    elif p == 'r045/hand45.json':
        doc = json.loads((root / p).read_bytes())
        q = sum(len(bytes.fromhex(doc[k])) for k in ('w','v'))
    elif p == 'r027/state.bin':
        q = n
    elif p.startswith(('r038/', 'r056/', 'r060/', 'r062/', 'r064/', 'r065/', 'r066/', 'r071/')):
        doc = json.loads((root / p).read_bytes())
        codes = {
            'r038': lambda: [doc['signed']],
            'r056': lambda: [doc['matrix']],
            'r060': lambda: [doc[k] for k in ('pooledByte', 'paceByte')],
            'r062': lambda: [doc['codes']],
            'r064': lambda: [a['q'] for a in doc['params'].values()],
            'r065': lambda: [doc[k]['codes'] for k in ('join','triple')],
            'r066': lambda: [doc['q']],
            'r071': lambda: [doc['weights']],
        }[p[:4]]()
        for b in map(np.asarray, codes):
            require(b.dtype.kind in 'iu' and b.min() >= -128 and b.max() <= 127, p)
            q += int(b.size)
        require(q + int(p.startswith('r038/')) == n, p)
    else:
        require(p.endswith(('.json', '.py')), p)
    require(q + f + d <= n, p)
    return q, f, d, n - q - f - d


def census(archive):
    raw = archive.read_bytes()
    require(sha256(raw).hexdigest() == SHA, 'player.zip SHA-256')
    result, seen = [], set()
    with TemporaryDirectory() as out, ZipFile(BytesIO(raw)) as z:
        root = Path(out)
        names = set(z.namelist())
        require(len(names) == len(z.infolist()) == 478, 'file names')
        require(all(not Path(n).is_absolute() and '..' not in Path(n).parts for n in names), 'member path')
        z.extractall(out)
        assets = {n for n in names if n.endswith(('.json','.bin','.npz'))}
        require(len(assets) == 129, 'data file coverage')
        for name, group in GROUPS.items():
            for row in parts(root, name):
                p, title = row['path'], row['component']
                require(p in names and (p,title) not in seen and row['evidence'], (p,title))
                seen.add((p,title))
                n, lost = row['count'], row['inactive']
                optional = n - lost if row.get('optional') else 0
                require(0 <= lost <= n, p)
                fields = (group, p, title, n, lost, optional, n - lost - optional,
                          *storage(root, row), row['table'], row['calibration'], row['evidence'])
                result.append(dict(zip(FIELDS, fields, strict=True)))
        require(assets <= {p for p,_ in seen}, 'unreviewed data')
        report = dict(sha256=SHA, download_bytes=len(raw), unpacked_bytes=sum(x.file_size for x in z.infolist()),
                      members=len(names), data_files=dict(Counter(Path(p).suffix for p in sorted(assets))),
                      predictor_files=len({r['path'] for r in result if r['fitted']}))
    rows = sorted(result, key=lambda r: (r['path'], r['component']))
    summary = lambda entries: {k:sum(r[k] for r in entries) for k in FIELDS[3:-1]}
    totals = summary(rows)
    require(totals['fitted'] == sum(totals[k] for k in FIELDS[4:7]) ==
            sum(totals[k] for k in FIELDS[7:11]), 'partition')
    report['total'] = totals
    report['groups'] = {g:summary([r for r in rows if r['group'] == g]) for g in GROUPS.values()}
    buf = StringIO()
    writer = csv.DictWriter(buf, fieldnames=FIELDS, lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return {'inventory.csv':buf.getvalue(), 'summary.json':json.dumps(report,indent=2)+'\n'}


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('zip', type=Path)
    cli.add_argument('--out', type=Path, help='Write a new inventory. Without --out, check the existing inventory.')
    args = cli.parse_args()
    documents = census(args.zip)
    for name, content in documents.items():
        if args.out:
            args.out.mkdir(parents=True, exist_ok=True)
            (args.out / name).write_bytes(content.encode())
        else:
            require((HERE / name).read_bytes() == content.encode(), name)
    print(documents['summary.json'], end='')
