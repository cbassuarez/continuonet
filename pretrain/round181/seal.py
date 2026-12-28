"""Construct the private general articulation trial on the R180 player."""
import argparse
import io
import json
from pathlib import Path
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
PARENT = '237cdda12f6955243ebdac710a41dfe1d64628f9428c9b9d231479c931b47d5a'


def seal(root, weights, out):
    sys.path.insert(0, str(root / 'release'))
    import build
    import serve
    out.mkdir(parents=True, exist_ok=True)
    previous = root / 'local/round180'
    parent = json.loads((previous / 'candidate.json').read_bytes())
    data, _ = serve.player_archive(previous / parent['source'], b'')
    if serve.sha(data) != PARENT or parent['after_sha256'] != PARENT:
        raise ValueError('Wrong listening parent')
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        info = json.loads(archive.read('r180/manifest.json'))
        files = {k: archive.read(k) for k in info['files']}
    for before, after in [
        ('ContinuoNet R180', 'ContinuoNet R181'),
        ('def round180(', 'def round181('),
        (' = round180\n', ' = round180 = round181\n'),
        ('verified23 = verified180 =', 'verified23 = verified181 = verified180 ='),
        ("model='R180'", "model='R181'"),
    ]:
        serve.edit(files, 'reader.py', before, after)
    for old in ("trace['model']!='R180'",'untreated R180 reference'):
        serve.edit(files, 'r024/strokes/strokes24.py', old, old.replace('180', '181'))
    files['README.md'] = files['README.md'].replace(b'R180', b'R181')
    ids=json.loads(weights)
    if (len(ids)!=50 or ids!=sorted(set(ids)) or
            any(len(x)!=64 or any(c not in '0123456789abcdef' for c in x) for x in ids)):
        raise ValueError('Expected the protected original readings')
    files['preserve181.json']=weights
    files['overhold181.py']=(HERE/'overhold181.py').read_bytes()
    serve.edit(files, 'adapt176.py', '        if not rules:return base',
               '''        if not rules:
            import overhold181,adapt176
            return overhold181.rehearse(read,args,kw,base,slots,adapt176)''')
    serve.edit(files, 'adapt176.py','def check(old,new,edits,masks):',
               "def check(old,new,edits,masks,marker='local176'):")
    serve.edit(files, 'adapt176.py',".get('local176')for n in edits.values()",".get(marker)for n in edits.values()")
    for name in ('lead','chosen'):
        line=f'        kb.commit({name},i,end)'
        serve.edit(files,'play.py',line,
                   '        import overhold181\n'
                   f'        if not (probe or omitted):{name}=overhold181.apply(kb.right,i,{name})\n'+line)
    with tempfile.TemporaryDirectory(dir=out) as t:
        folder = Path(t) / 'player'
        for name, content in files.items():
            dest = folder / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(content)
        return build.seal(folder, out, parent, '181')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--protected', required=True, type=Path)
    cli.add_argument('--out', required=True, type=Path)
    args = cli.parse_args()
    print(json.dumps(seal(HERE.parents[1], args.protected.read_bytes(), args.out.resolve()), indent=2))
