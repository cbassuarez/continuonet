"""Build a private trial with duration-dependent two-key returns."""
import argparse
import io
import json
from pathlib import Path
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
PARENT = '41b9079e2e003b491d9095b23d231bf2b1b06ab1a7983bd6401c17d73340d7f9'


def validate(weights):
    data = json.loads(weights)
    if set(data) != {'limits','permits'} or len(data['permits'])!=3:
        raise ValueError('Expected three selected motions')
    for n,p,q,digest in data['permits']:
        if (type(n) is not int or n not in (7,9,11) or not 0<=p<=127 or
                not 0<=q<=127 or not 0<abs(p-q)<=2 or
                len(digest)!=64 or any(x not in '0123456789abcdef' for x in digest)):
            raise ValueError('Bad contact certificate')
    r = data['limits']
    if (set(r)!={'bounds','pace','closing','run'} or
            len(r['bounds'])!=6 or
            not all(a<=b<=600 for a,b in zip([45,120,180,260,325,390],r['bounds'])) or
            not 120<=r['closing']<=180 or not 70<=r['pace']<=110 or not 1<=r['run']<=3):
        raise ValueError('Unsupported timing envelope')



def seal(root, weights, out):
    sys.path.insert(0, str(root / 'release'))
    import build
    import serve
    out.mkdir(parents=True, exist_ok=True)
    previous = root / 'local/round179'
    parent = json.loads((previous / 'candidate.json').read_bytes())
    data, _ = serve.player_archive(previous / parent['source'], b'')
    if serve.sha(data) != PARENT or parent['after_sha256'] != PARENT:
        raise ValueError('Wrong listening parent')
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        info = json.loads(archive.read('r179/manifest.json'))
        files = {k: archive.read(k) for k in info['files']}
    for before, after in [
        ('ContinuoNet R179', 'ContinuoNet R180'),
        ('def round179(', 'def round180('),
        (' = round179\n', ' = round179 = round180\n'),
        ('verified23 = verified179 =', 'verified23 = verified180 = verified179 ='),
        ("model='R179'", "model='R180'"),
    ]:
        serve.edit(files, 'reader.py', before, after)
    for old in ("trace['model']!='R179'",'untreated R179 reference'):
        serve.edit(files, 'r024/strokes/strokes24.py', old, old.replace('179', '180'))
    files['README.md'] = files['README.md'].replace(b'R179', b'R180')
    validate(weights)
    files['trill180.py'] = (HERE / 'trill180.py').read_bytes()
    files['trill180.json'] = weights
    serve.edit(files, 'sustain178.py',
               '    return selected, original, choices[rank]', '''    import trill180
    choice = trill180.select(choices[rank], context179.context(base,shape))
    return selected, original, choice''')
    serve.edit(files, 'sustain178.py', '    result.sort(key=lambda x:x[0])',
               '''    import trill180
    trill180.arm(p.kb,trial)
    result.sort(key=lambda x:x[0])''')
    serve.edit(files, 'keybed.py',
               "                ready=max(old['onset']+146*MS,old['off']+49*MS)",
               """                ms = 146
                if getattr(self,'fast180',None):
                    import trill180
                    ms = trill180.attack_ms(self,old,a,m,hand,kind)
                ready=max(old['onset']+ms*MS,old['off']+49*MS)""")
    serve.edit(files, 'keyaudit.py',
               '    rows = [(time(a),time(b),m,tr) for a,b,m,tr in sorted(notes)]',
               '    score = sorted(notes)\n    rows = [(time(a),time(b),m,tr) for a,b,m,tr in score]')
    serve.edit(files, 'keyaudit.py', '    for a,b,m,tr in rows:',
               '    permits = None\n    for a,b,m,tr in rows:')
    serve.edit(files, 'keyaudit.py', "            c['under_145ms'] += fast", """            c['under_145ms'] += fast
            if fast and not tight and tr==old==2:
                if permits is None:
                    import trill180
                    permits = trill180.authorized(rows,ppq,score)
                if (t,u,a,m) in permits:
                    c['trill_under_145ms'] += 1
                    fast = False""")
    serve.edit(files, 'keyaudit.py',
               'Longer overlaps of group pitch sets, single repeats and neighbour returns are descriptive. They neither trigger failures nor waive key recovery checks.',
               'Only complete certified two-key trills admit faster returns. The release minimum still applies.')
    serve.edit(files, 'assess10.py', '    for event in p[\'cadential\'][\'cadences\']:', """    if q['counts']['under_145ms']:
        totals['trill_under_145ms'] = q['counts'].get('trill_under_145ms',0)
        totals['unapproved_returns'] = totals['under_145ms'] - totals['trill_under_145ms']
    for event in p['cadential']['cadences']:""")
    for path in ('legacy06.py','validate06.py'):
        serve.edit(files, path, "'cadential_gaps','under_145ms',",
                   "'cadential_gaps','unapproved_returns',")
    with tempfile.TemporaryDirectory(dir=out) as t:
        folder = Path(t) / 'player'
        for name, content in files.items():
            dest = folder / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(content)
        return build.seal(folder, out, parent, '180')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--weights', required=True, type=Path)
    cli.add_argument('--out', required=True, type=Path)
    args = cli.parse_args()
    print(json.dumps(seal(HERE.parents[1], args.weights.read_bytes(), args.out.resolve()), indent=2))
