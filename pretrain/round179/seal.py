"""Rebuild the private contour revision without exporting any listening data."""
import argparse
import io
import json
from pathlib import Path
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
PARENT = 'a67bff9b34a504c83977058d57e2adba3ec99a35b4805044d24eebcac22d8858'


def seal(root, weights, out):
    sys.path.insert(0, str(root / 'release'))
    import build
    import serve
    out.mkdir(parents=True, exist_ok=True)
    previous = root / 'local/round178'
    parent = json.loads((previous / 'candidate.json').read_bytes())
    data, _ = serve.player_archive(previous / parent['source'], b'')
    if serve.sha(data) != PARENT or parent['after_sha256'] != PARENT:
        raise ValueError('Wrong listening parent')
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        info = json.loads(archive.read('r178/manifest.json'))
        files = {k: archive.read(k) for k in info['files']}
    for before, after in [
        ('ContinuoNet R178', 'ContinuoNet R179'),
        ('def round178(', 'def round179('),
        (' = round178\n', ' = round178 = round179\n'),
        ('verified23 = verified178 =', 'verified23 = verified179 = verified178 ='),
        ("model='R178'", "model='R179'"),
    ]:
        serve.edit(files, 'reader.py', before, after)
    for old in ("trace['model']!='R178'",'untreated R178 reference'):
        serve.edit(files, 'r024/strokes/strokes24.py', old, old.replace('178', '179'))
    files['README.md'] = files['README.md'].replace(b'R178', b'R179')
    # Preserve all selection weights, masks, and original fallbacks verbatim.
    params = json.loads(weights)
    vectors = ('quick', 'gather', 'typical')
    if (set(params) != {*vectors, 'pace', 'contrast'} or
            any(type(params[k]) is not list or len(params[k]) != 7 or
                any(type(v) not in (float, int) or not -1 <= v <= 1 for v in params[k])
                for k in vectors) or
            not .04 <= params['pace'] <= .20 or not 0 <= params['contrast'] <= .6):
        raise ValueError('Expected only the aggregate timing parameters')
    files['context179.py'] = (HERE / 'context179.py').read_bytes()
    files['shape179.json'] = weights
    serve.edit(files, 'sustain178.py', '    choices = list(shapes(shape))',
               '    import context179\n'
               '    choices = list(context179.shapes(shape,context179.context(base,shape)))')
    with tempfile.TemporaryDirectory(dir=out) as t:
        folder = Path(t) / 'player'
        for name, content in files.items():
            dest = folder / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(content)
        return build.seal(folder, out, parent, '179')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--weights', required=True, type=Path)
    cli.add_argument('--out', required=True, type=Path)
    args = cli.parse_args()
    print(json.dumps(seal(HERE.parents[1], args.weights.read_bytes(), args.out.resolve()), indent=2))
