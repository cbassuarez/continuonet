"""Build a sealed, inference-only player without exporting the research tree."""
import argparse
import ast
import io
import json
from pathlib import Path
import re
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(HERE), str(ROOT / 'dev')]
import serve

EXCLUDE = {'checkpoint.json', 'expect06.json', 'exercises.json'}
REQUIRED = {'SOURCES.md', 'ACoRD-LICENSE.txt', 'MR06-SOURCES.md', 'RUN-MR06.md',
            'studies/repeats/tavern/LICENSE', 'PERIOD-CREDITS.json', 'REENTRY-CREDITS.json',
            'BAR-CREDITS.json', 'ANSWER-CREDITS.json', 'r053/editions.json'}


def require(ok, why):
    if not ok:
        raise ValueError(why)


def canonical(obj):
    return (json.dumps(obj, indent=2, sort_keys=True, allow_nan=False) + '\n').encode()


def reachable(files):
    """Include conditional imports, including validation, plus package initializers."""
    names = {f[:-3].replace('/', '.'): f for f in files if f.endswith('.py')}
    todo = ['reader', 'assess10', 'acoustics11', 'figcheck', 'figures', 'record']
    seen = set()
    while todo:
        name = todo.pop()
        if name in seen or name not in names:
            continue
        seen.add(name)
        for node in ast.walk(ast.parse(files[names[name]], names[name])):
            if isinstance(node, ast.Import):
                todo.extend(a.name for a in node.names)
            elif isinstance(node, ast.ImportFrom):
                package = name.split('.')[:-node.level] if node.level else []
                if node.module:
                    package.append(node.module)
                todo.append('.'.join(package))
                todo.extend('.'.join(package + [a.name]) for a in node.names)
    return {names[n] for n in seen} | {f for f in files if f.endswith('/__init__.py')}


def remove_exercises(files):
    # Recognition of exact input with additional guards is still possible.
    # The six private texts, reference MIDI tests and CLI presets are not.
    index = {uid: dict(key=e['key'], meter=e['meter'], digest=serve.sha(e['text'].encode()))
             for uid,e in json.loads(files['exercises.json']).items()}
    require(len(index) == 6, 'Review changes to historical exercise inputs')
    files['exercise-index.json'] = canonical(index)
    legacy = files['legacy06.py'].decode()
    legacy = legacy[:legacy.index('def preset(')] + legacy[legacy.index('def _score_id('):legacy.index('def main():')]
    files['legacy06.py'] = (legacy.rstrip() + '\n').encode()
    edit = serve.edit
    edit(files, 'legacy06.py', "Path('exercises.json')", "Path('exercise-index.json')")
    edit(files, 'legacy06.py', "config['text']==e['text']", "sha256(config['text'].encode()).hexdigest()==e['digest']")
    # Retain the independent reference check as a digest. Check the bass,
    # required pitches and timing against the parsed input before validating
    # coverage. The inference package has no worked-out study score.
    old = files['sound19.py'].decode()
    require(serve.sha(files['sound19.py']) == '25656e4c3ec7942c710f50e57e076642ca6603256b6f7fb7581235c8b1847105',
            'Review changes to the reference validator')
    # SHA-256 of the original [SCORE, DUR] table encoded with json.dumps.
    digest = '8bb2b18b080db387961f195366e31302b4caac8d16fcf262a29cf0cb7c022768'
    guard = '''"""Validate a caller-supplied score and its sixths without shipping a score."""
import json
from hashlib import sha256

''' + old[old.index('def fraction('):old.index('def verify(data):')].rstrip() + '\n'
    files['sound19.py'] = guard.encode()
    edit(files, 'sound19.py', 'def inspect(ns,q):', """def inspect(ns,q,slots):
    SCORE = []
    DUR = []
    for s in slots:
        deg = s['degrees']
        sixth = int(6 in deg)
        SCORE.append((s['b'], deg[3], deg[6 if sixth else 5], sixth))
        DUR.append(int(s['d']))
        if s['d'] != DUR[-1]:
            raise ValueError('Incorrect exercise duration')
    if sha256(json.dumps([SCORE,DUR]).encode()).hexdigest() != '""" + digest + """':
        raise ValueError('Incorrect exercise structure')""")
    edit(files, 'legacy06.py', 'sound19.inspect(notes,ppq)', "sound19.inspect(notes,ppq,piece['structure'])")
    edit(files, 'validate06.py', 'sound19.inspect(ns,q)', "sound19.inspect(ns,q,p['structure'])")
    for k in EXCLUDE:
        del files[k]


def load_parent(number):
    parent = json.loads((ROOT / f'pretrain/round{number}/candidate.json').read_bytes())
    player = ROOT / f'local/round{number}' / parent['source']
    data, _ = serve.player_archive(player, b'')
    require(serve.sha(data) == parent['after_sha256'], 'Unexpected parent ZIP')
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        meta = json.loads(z.read(f'r{number}/manifest.json'))
        require(parent['checkpoint'] == meta['sha256'], 'Unexpected parent manifest')
        files = {k: z.read(k) for k in meta['files']}
    return parent, files


def stage(source, version, compact, folder):
    parent, files = load_parent(source)
    keep = reachable(files)
    for name in list(files):
        if name.endswith('.py') and name not in keep:
            del files[name]
    remove_exercises(files)
    if source != version:
        for before,after in [
            (f'ContinuoNet R{source}', f'ContinuoNet R{version}'),
            (f'def round{source}(', f'def round{version}('),
            (f' = round{source}\n', f' = round{source} = round{version}\n'),
            (f'verified23 = verified{source} =', f'verified23 = verified{version} = verified{source} ='),
            (f"model='R{source}'", f"model='R{version}'"),
        ]:
            serve.edit(files, 'reader.py', before, after)
        for before in [f"trace['model']!='R{source}'",f'untreated R{source} reference']:
            serve.edit(files,'r024/strokes/strokes24.py',before,before.replace(source,version))
    files['README.md'] = (HERE/'PLAYER.md').read_text().replace('{ROUND}', version).encode()
    for name, content in files.items():
        dest = folder/name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(content)
    if compact:
        from compact import install
        install(folder)
    return parent


def seal(folder, out, parent, version):
    files = {p.relative_to(folder).as_posix():p.read_bytes() for p in sorted(folder.rglob('*')) if p.is_file()}
    require(REQUIRED <= files.keys(), 'Missing source attribution')
    require(not (files.keys() & EXCLUDE), 'Historical study fixtures must stay local')
    for name, raw in files.items():
        require(not name.endswith(('.pyc','.mid','.wav','.flac','.mp3','.sqlite3','.log','.zip')), name)
        require(b'/Users/' not in raw and b'/private/tmp/' not in raw, 'Machine-specific path in '+name)
        if name.endswith('.py'):
            compile(raw, name, 'exec')
    digest = serve.fingerprint(files)
    ledger = f'r{version}/manifest.json'
    files[ledger] = canonical(dict(name='ContinuoNet R'+version, entry='reader.round'+version,
        status='research', parent_zip=parent['after_sha256'], sha256=digest,
        files={k:serve.sha(v) for k,v in files.items()}))
    target = out / ('player-' + digest[:12])
    with zipfile.ZipFile(folder.with_suffix('.zip'), 'w') as z:
        for name,raw in sorted(files.items()):
            z.writestr(zipfile.ZipInfo(name),raw,zipfile.ZIP_DEFLATED,compresslevel=9)
    (folder/ledger).parent.mkdir(parents=True, exist_ok=True)
    (folder/ledger).write_bytes(files[ledger])
    if not target.exists():
        folder.rename(target)
    archive = target.with_suffix('.zip')
    if not archive.exists():
        folder.with_suffix('.zip').rename(archive)
    elif archive.read_bytes() != folder.with_suffix('.zip').read_bytes():
        raise ValueError('Existing archive differs')
    data,count = serve.player_archive(target,b'')
    require(count == len(files), 'Unverified output')
    spec = dict(source=target.name, parent=parent['after_sha256'], checkpoint=digest, after_sha256=serve.sha(data))
    (out/'candidate.json').write_bytes(canonical(spec))
    return spec


def build(source, version, out, compact=False):
    require(re.fullmatch('[0-9]{3}',source) and re.fullmatch('[0-9]{3}',version), 'Expected three digits')
    out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out) as work:
        folder=Path(work)/'player'
        parent=stage(source,version,compact,folder)
        return seal(folder,out,parent,version)


if __name__ == '__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--parent', required=True)
    cli.add_argument('--version')
    cli.add_argument('--out', type=Path, required=True)
    cli.add_argument('--compact',action='store_true')
    args=cli.parse_args()
    print(json.dumps(build(args.parent,args.version or args.parent,args.out.resolve(),args.compact),indent=2))
