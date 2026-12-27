"""Retain the ordinary automatic plan when requesting an isolated stroke or turn."""
from pathlib import Path
from hashlib import sha256
import json, sys, shutil, zipfile
D = Path(__file__).resolve().parent
L = D.parents[1] / 'local/round058'
sys.path.insert(0, str(D.parent))
from round025.build import edit, hashes, seal
PIN = '294b18a1a646025fd7e073ade3a3d4b6ec7d93b9ab074e089fef8684b23c5077'
BASE = L.parent / 'round056/player-67eddc763680.zip'


def stage(player):
    assert sha256(BASE.read_bytes()).hexdigest() == PIN
    with zipfile.ZipFile(BASE) as z:
        files = json.loads(z.read('r056/manifest.json'))['files']
        z.extractall(player, sorted(files))
    assert hashes(player) == files
    dest = player / 'r058'
    dest.mkdir()
    shutil.copyfile(D / 'order58.py', dest / 'order58.py')
    reader = player / 'reader.py'
    for before, after in [('ContinuoNet R056','ContinuoNet R058'),('def round056(','def round058('),
         ('round055 = round056','round055 = round056 = round058'),
         ('verified56 = verified55','verified58 = verified56 = verified55'),("model='R056'","model='R058'"),
         ('from r054 import perform54','from r054 import perform54\nfrom r058 import order58'),
         ('@perform54.compose(_LOCK)\n@bass47.ordered(_LOCK)',
          '@bass47.ordered(_LOCK)\n@perform54.compose(_LOCK)\n@order58.timed(_LOCK)')]:
        edit(reader, before, after)
    stroke = player / 'r024/strokes/strokes24.py'
    edit(stroke, "trace['model']!='R056'", "trace['model']!='R058'")
    edit(stroke, 'untreated R056 reference', 'untreated R058 reference')
    # Keep the existing request validation for continuous rolls, endings and studies.
    ordered = player / 'r047/bass47.py'
    edit(ordered, '''            if (upper is None)==(choice is None):
                if not rehearse43.ordinary(kw) or kw.get('florid')==0:
                    return read(*args,**kw)
                from r052 import roll52
                with lock:
                    p=read(*args,**kw)
                    request=kw.get('continuation')
                    with commit31.window(request,None):
                        return roll52.apply(p,request)''',
    '''            from r054 import flow54
            from r058 import order58
            rolling=isinstance(upper,dict) and upper.get('mode') in (*flow54.MODES,'elide')
            if (upper is None)==(choice is None) or rolling or kw.get('ending') is not None:
                return read(*args,**kw)''')
    edit(ordered, '                base=read(*args,**plain)',
                  '                base=order58.completed(read(*args,**plain))')
    edit(player / 'r048/upper48.py', '    blocked=memory42.protected(p)', '''    blocked=memory42.protected(p)
    if 'prior52' in p['round024']:
        blocked.add(p['structure'][p['round024']['prior52']['change']['slot']]['event'])''')
    note = player / 'README.md'
    note.write_text('# R058 · Preserve the completed hand before a local gesture\n\n'
                    'Research only. All R056 credits apply.\n\n' + note.read_text())


if __name__ == '__main__':
    p = seal(stage, L, PIN, '058')
    spec = dict(source=p.name, parent=PIN, checkpoint=json.loads((p / 'r058/manifest.json').read_bytes())['sha256'],
                after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D / 'candidate.json').write_text(json.dumps(spec, indent=1) + '\n')
    print(p)
