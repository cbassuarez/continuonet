"""Construct the private timing and scalar trial on the R181 player."""
import argparse
import io
import json
from pathlib import Path
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
PARENT = '1407a645546dd4aaffd58a9284213dcd58abef68e070237cb1535cf2951f9095'


def seal(root, weights, out):
    sys.path.insert(0, str(root / 'release'))
    import build
    import serve
    out.mkdir(parents=True, exist_ok=True)
    previous = root / 'local/round181'
    parent = json.loads((previous / 'candidate.json').read_bytes())
    data, _ = serve.player_archive(previous / parent['source'], b'')
    if serve.sha(data) != PARENT or parent['after_sha256'] != PARENT:
        raise ValueError('Wrong listening parent')
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        info = json.loads(archive.read('r181/manifest.json'))
        files = {k: archive.read(k) for k in info['files']}
    for before, after in [
        ('ContinuoNet R181', 'ContinuoNet R182'),
        ('def round181(', 'def round182('),
        (' = round181\n', ' = round181 = round182\n'),
        ('verified23 = verified181 =', 'verified23 = verified182 = verified181 ='),
        ("model='R181'", "model='R182'"),
    ]:
        serve.edit(files, 'reader.py', before, after)
    for old in ("trace['model']!='R181'",'untreated R181 reference'):
        serve.edit(files, 'r024/strokes/strokes24.py', old, old.replace('181', '182'))
    files['README.md'] = files['README.md'].replace(b'R181', b'R182')
    assert files['preserve181.json']==weights
    files['passage182.py']=(HERE/'passage182.py').read_bytes()
    serve.edit(files,'adapt176.py',
        'return overhold181.rehearse(read,args,kw,base,slots,adapt176)',
        'import passage182\n            return passage182.rehearse(read,args,kw,base,slots,adapt176)')
    serve.edit(files,'play.py','        kb.commit(lead,i,end)',
        '        import passage182\n        if not (probe or omitted):lead=passage182.apply(kb.right,i,lead)\n        kb.commit(lead,i,end)')
    serve.edit(files,'play.py','        kb.commit(chosen,i,end)',
        '        import passage182\n        if not probe:chosen=passage182.answer(kb.right,i,chosen)\n        kb.commit(chosen,i,end)')
    with tempfile.TemporaryDirectory(dir=out) as t:
        folder = Path(t) / 'player'
        for name, content in files.items():
            dest = folder / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(content)
        return build.seal(folder, out, parent, '182')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--protected', required=True, type=Path)
    cli.add_argument('--out', required=True, type=Path)
    args = cli.parse_args()
    print(json.dumps(seal(HERE.parents[1], args.protected.read_bytes(), args.out.resolve()), indent=2))
