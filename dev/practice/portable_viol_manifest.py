"""Inventory only. Run .venv/bin/python -IB dev/practice/portable_viol_manifest.py

Inspect the existing bow-rest snapshot in memory. No server, player archive
creation on disk, recording copy, deployment or shared bridge installation.
"""
import ast
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
LOCAL=ROOT/'local/instrument_practice'
OUT=LOCAL/'portable/viol'
PIN='4b0a54f1f7bedcd14809a24b5ceb5ff83f651a48ad56117c8369273c1068aa88'
FLAGS=dict(ROUND=120,SPEAK=2,ENTRANCE=2,BOW_RHYTHM=1,SLUR=1,FIGURE=1,INSIDE=1,
           SECOND=1,UNISSON=1,HANDOFF=1,SUSTAIN=2,PLACEMENT=1,BOW_BARS=1,
           STRAIN_PLACEMENT=1,BALANCE=1,PAIRED=1,BOW_REST=1)
MODELS=['hands','time','rhythm','divisions','inside_weights','second_weights','unisson_levels']
SHARED={'figures':['read','keyinfo'],'r024.ledger24':['fingerprint'],'r029.join29':['require','state_of']}


def digest(raw):
    return dict(bytes=len(raw),sha256=sha256(raw).hexdigest())


def imports(files):
    todo=['string_player','inside_return','second_course','unisson']
    seen=set()
    dependencies=set()
    while todo:
        m=todo.pop()
        if m in seen:
            continue
        seen.add(m)
        for n in ast.walk(ast.parse(files['practice/'+m+'.py'])):
            if isinstance(n,(ast.ImportFrom,ast.Import)):
                for name in [n.module] if isinstance(n,ast.ImportFrom) else [a.name for a in n.names]:
                    if name.split('.')[0] in sys.stdlib_module_names:
                        continue
                    if 'practice/'+name+'.py' in files:
                        todo.append(name)
                    else:
                        dependencies.add(name)
    assert dependencies==set(SHARED)
    return sorted('practice/'+m+'.py' for m in seen)


def compare_api():
    paths=[ROOT/'local/round120/player-4f134d4cd3f6',ROOT/'local/round165/player-87834deebbb4']
    rows={}
    for module,names in SHARED.items():
        files=[(p/(module.replace('.','/')+'.py')).read_bytes() for p in paths]
        def shape(raw):
            return {f.name:ast.dump(f) for f in ast.parse(raw).body
                    if isinstance(f,ast.FunctionDef) and f.name in names}
        a,b=map(shape,files)
        rows[module]={n:a[n]==b[n] for n in names}
    return rows


def inventory():
    for key in list(os.environ):
        if key.startswith('CONTINUONET_') and key!='CONTINUONET_SITE':
            del os.environ[key]
    for k,v in FLAGS.items():
        os.environ['CONTINUONET_'+k]=str(v)
    sys.path.insert(0,str(HERE))
    import preview
    files,info=preview.snapshot()
    prefix='recorded/viol/'
    bank=json.loads(files[prefix+'manifest.json'])
    sustain=json.loads(files[prefix+'sustain.json'])
    assert bank['archive']==sustain['source'] and bank['license']==sustain['license']
    assert sustain['audio']==digest(files[prefix+'sustain.wav'])['sha256']
    assert info['sustainRepair']==digest(files['strings.js'])['sha256']
    assert info['recordings']['viol']==json.loads(files['practice/unisson_levels.json'])['bank']
    assert all(x.encode() in files['index.html'] for x in (bank['credit'],bank['license'],bank['url']))
    assert b"import pedal_improv" in files['bridge.py'] and b'string_player.POSITIONS' in files['bridge.py']
    names={r['file'] for rows in bank['notes'].values() for r in rows}
    assert names==set(sustain['files'])
    audio=[prefix+name for name in sorted(names)]
    indices=[prefix+'manifest.json',prefix+'sustain.json',prefix+'sustain.wav']
    assert set(audio+indices)=={k for k in files if k.startswith('recorded/')}
    modules=imports(files)
    models=['practice/'+name+'.json' for name in MODELS]
    groups=dict(flac=audio,indicesAndSustain=indices,projection=modules,tables=models,sampler=['strings.js'])
    public={p:dict(group=g,**digest(files[p])) for g,paths in groups.items() for p in paths}
    assert all(x.removeprefix('practice/').encode() in files['worker.js'] for x in modules+models)
    grouped={g:dict(count=len(paths),bytes=sum(len(files[p]) for p in paths)) for g,paths in groups.items()}
    excluded=sorted(k for k in files if k.startswith('practice/') and k not in public)
    shared=['address.js','audio.js','bridge.py','index.html','script.js','take.js','worker.js']
    # Include only byte references to the practice wiring. The actual keyboard
    # wrapper and local-checkpoint UI are outside the portable dependencies.
    inputs=['preview.py','recordings.py','bow_patch.py','bow_clock.py','viol_transition_patch.py',
            'sustain_patch.py','strings.js','release.js','bow_contact.js','bow_slur.js',
            'unisson_balance.js','sustain.js','sustain_soften.js']
    local=['sources/viol/licenseandreadme.txt','banks/viol/manifest.json','banks/tasto/manifest.json']
    source_files=[HERE/n for n in inputs]+[LOCAL/n for n in local]
    unused={}
    for kind in ['viol','tasto']:
        for path in sorted((LOCAL/'banks'/kind).glob('*.flac')):
            if path.name not in names:
                unused[path.relative_to(ROOT).as_posix()]=digest(path.read_bytes())
    # A checkout change can alter session metadata alone. Pin the actual
    # dependency bytes independently of that mutable local identity.
    pin=sha256(json.dumps(public,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    return dict(reference=PIN,checkpoint=info['checkpoint'],scope='Inventory only, no release',
                publicPrefix='/labs/continuonet/',bytes=sum(v['bytes'] for v in public.values()),
                groups=grouped,inventorySHA256=pin,required=public,
                credit={k:bank[k] for k in ('credit','url','license','archive')},
                sustainCredit=sustain['credit'],
                flacClasses=dict(Counter('tasto' if 'tasto' in p else 'ordinary' for p in audio)),
                adapterReferenceOnly={p:digest(files[p]) for p in shared},
                localReferenceOnly={p.relative_to(ROOT).as_posix():digest(p.read_bytes()) for p in source_files},
                excludedBankFiles=unused,excludedPractice={k:digest(files[k]) for k in excluded},
                excludedPatterns=['sources/viol/**','sustain/calibration/** except sustain.json and sustain.wav',
                    '*/listen/**','*/room/**','control-strings.js','baseline.js','checkpoint.js',
                    'plain/**','dev/practice/allemanda_click.*','local/round120/**'],
                sharedFunctionASTMatchesR120vsR165=compare_api())


if __name__=='__main__':
    assert __debug__
    result=inventory()
    OUT.mkdir(exist_ok=True,parents=True)
    path=OUT/'manifest.json'
    content=json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n'
    if path.exists():
        assert path.read_text()==content, 'Dependency inventory changed'
    else:
        with path.open('x') as h:
            h.write(content)
    print({k:v for k,v in result.items() if k in ('bytes','groups','inventorySHA256','flacClasses',
                                                  'sharedFunctionASTMatchesR120vsR165')})
    print('Excluded',len(result['excludedBankFiles']),'unmounted FLACs and',len(result['excludedPractice']),'practice resources')
