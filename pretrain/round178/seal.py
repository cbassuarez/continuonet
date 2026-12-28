"""Rebuild the private contour revision without exporting any listening data."""
import argparse
import io
import json
from pathlib import Path
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
PARENT = '62cf3c47c87eb328ac46d6b1b54f106c1460cd8ab318970fb7945aa8b9306dc1'


def validate(parent, weights):
    old = json.loads(parent)
    new = json.loads(weights)
    before = old.pop('regions')
    after = new.pop('regions')
    if new != old or not after.keys() <= before.keys():
        raise ValueError('The learned parameters and support must stay fixed or shrink')
    changed = []
    for code, rules in before.items():
        remaining = list(after.get(code, ()))
        for rule in rules:
            revised = rule['axis'] in ('regular', 'tight')
            expected = dict(rule, sustain178=0) if revised else rule
            if remaining and remaining[0] == expected:
                remaining.pop(0)
                if revised:
                    changed.append('trill')
            elif rule['axis'] == 'pulse':
                changed.append('withdraw')
            else:
                raise ValueError('Unexpected mask, cost, or admission change')
        if remaining:
            raise ValueError('Unreviewed directions')
    if sorted(changed) != ['trill'] * 6 + ['withdraw'] * 2:
        raise ValueError('Unexpected comparison set')


def seal(root, weights, out):
    sys.path.insert(0, str(root / 'release'))
    import build
    import serve
    out.mkdir(parents=True, exist_ok=True)
    previous = root / 'local/round176'
    parent = json.loads((previous / 'candidate.json').read_bytes())
    data, _ = serve.player_archive(previous / parent['source'], b'')
    if serve.sha(data) != PARENT or parent['after_sha256'] != PARENT:
        raise ValueError('Wrong listening parent')
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        info = json.loads(archive.read('r176/manifest.json'))
        files = {k: archive.read(k) for k in info['files']}
    for before, after in [
        ('ContinuoNet R176', 'ContinuoNet R178'),
        ('def round176(', 'def round178('),
        (' = round176\n', ' = round176 = round178\n'),
        ('verified23 = verified176 =', 'verified23 = verified178 = verified176 ='),
        ("model='R176'", "model='R178'"),
    ]:
        serve.edit(files, 'reader.py', before, after)
    for old in ("trace['model']!='R176'",'untreated R176 reference'):
        serve.edit(files, 'r024/strokes/strokes24.py', old, old.replace('176', '178'))
    files['README.md'] = files['README.md'].replace(b'R176', b'R178')
    validate(files['weights176.json'], weights)
    files['weights176.json'] = weights
    files['sustain178.py'] = (HERE / 'sustain178.py').read_bytes()
    line = "        log('offer',code[:10])"
    serve.edit(files, 'adapt176.py', line, line + """
        if any('sustain178' in rule for rule in rules):
            import sustain178, adapt176
            result=sustain178.rehearse(read,args,kw,base,slots,rules,adapt176)
            if result is not None:return result""")
    with tempfile.TemporaryDirectory(dir=out) as t:
        folder = Path(t) / 'player'
        for name, content in files.items():
            dest = folder / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(content)
        return build.seal(folder, out, parent, '178')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--weights', required=True, type=Path)
    cli.add_argument('--out', required=True, type=Path)
    args = cli.parse_args()
    print(json.dumps(seal(HERE.parents[1], args.weights.read_bytes(), args.out.resolve()), indent=2))
