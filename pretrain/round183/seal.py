"""Assemble the general R182 playing path from the verified compact base and tracked code."""
import argparse
import ast
import json
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = 'a5a2f45b477471d35cf18f51d29019057fc0ecda742cce9c756619ceebabcfba'
# The parent in the comparison ledger identifies the player being tested for
# equivalent behaviour. Its archive is never opened by the public build.
REFERENCE = 'f3c3a1dc5be7e898c63a795bbbbad6308ead0504b24456855767fbeae73fdec4'


def functions(source, names):
    """Copy named functions only, never importing the trial or its data loaders."""
    text = source.read_text()
    parts = {n.name: ast.get_source_segment(text, n) for n in ast.parse(text).body
             if isinstance(n, ast.FunctionDef)}
    return ('\n\n'.join(parts[name] for name in names) + '\n').encode()


def assemble(root, out):
    sys.path.insert(0, str(root / 'release'))
    import build
    import serve

    parent, files = build.load_parent('175')
    build.require(parent['after_sha256'] == BASE, 'Expected the verified compact R175 archive')
    pretrain = root / 'pretrain'
    edit = serve.edit
    for old, new in [
        ('ContinuoNet R175', 'ContinuoNet R183'),
        ('def round175(', 'def round183('),
        (' = round175\n', ' = round175 = round183\n'),
        ('verified23 = verified175 =', 'verified23 = verified183 = verified175 ='),
        ("model='R175'", "model='R183'"),
        ('@spacing.place', 'import articulation183\n\n@articulation183.perform\n@spacing.place'),
    ]:
        edit(files, 'reader.py', old, new)
    for old in ("trace['model']!='R175'", 'untreated R175 reference'):
        edit(files, 'r024/strokes/strokes24.py', old, old.replace('175', '183'))
    files['README.md'] = (root / 'release/PLAYER.md').read_text().replace('{ROUND}', '183').encode()

    edit(files, 'README.md', 'G3*4 | C3*4', 'G3:4-3*4 | C3*4')
    edit(files, 'README.md', "instrument='harpsichord', bpm=84, passes=1, seed=71102",
         "instrument='organ', bpm=84, passes=1, seed=426")
    edit(files, 'README.md', 'import reader', 'from pathlib import Path\nimport reader')
    edit(files, 'README.md', "print(len(take['actions']), len(midi))", 'Path("suspension.mid").write_bytes(midi)')

    files['gesture176.py'] = functions(pretrain / 'round176/gesture.py', ('vector', 'alternating'))
    files['articulation183.py'] = ((HERE / 'articulation.py').read_bytes() + b'\n\n' +
                                   functions(pretrain / 'round176/adapt.py', ('check',)))
    edit(files, 'articulation183.py', 'def check(old,new,edits,masks):',
         'def check(old,new,edits,masks,*,marker):')
    edit(files, 'articulation183.py', ".get('local176')for n in edits.values()", ".get(marker)for n in edits.values()")

    files['overhold181.py'] = (pretrain / 'round181/overhold181.py').read_bytes()
    files['passage182.py'] = (pretrain / 'round182/passage182.py').read_bytes()
    # Omit the entire exemption mechanism. No per-reading selector or exception list.
    for line in ('from functools import lru_cache', 'import json', 'from pathlib import Path'):
        edit(files, 'overhold181.py', line + '\n', '')
    edit(files, 'overhold181.py', """@lru_cache(1)
def preserved():
    return frozenset(json.loads(Path(__file__).with_name('preserve181.json').read_bytes()))


""", '')
    edit(files, 'overhold181.py', "base['round024']['sha256'] in preserved() or ", '')
    edit(files, 'passage182.py', """ or base['round024']['sha256'] in holds.preserved()
        or original['round024']['sha256'] in holds.preserved()""", '')
    for name, guard, method in [('lead', 'not (probe or omitted)', 'apply'), ('chosen', 'not probe', 'answer')]:
        commit = f'        kb.commit({name},i,end)'
        edit(files, 'play.py', commit,
             '        import overhold181, passage182\n'
             f'        if not (probe or omitted):{name}=overhold181.apply(kb.right,i,{name})\n'
             f'        if {guard}:{name}=passage182.{method}(kb.right,i,{name})\n' + commit)
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out) as temp:
        folder = Path(temp) / 'player'
        for name, content in files.items():
            path = folder / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
        return build.seal(folder, out, {'after_sha256': REFERENCE}, '183')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--out', required=True, type=Path)
    args = cli.parse_args()
    print(json.dumps(assemble(ROOT, args.out.resolve()), indent=2))
