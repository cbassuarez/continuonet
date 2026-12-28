"""Rebuild the keyboard studies from the archived R172 parent, then integrate them."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys
import zipfile

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent)]
from round025.build import edit,seal,hashes
from round023.build import fingerprint
import debt

ROOT=HERE.parents[1]
PARENT='17930332b76222bc6fa1cf438285b03e1521faa91eb090478ff212122af8c747'
AUDITION='bc6f38dbda87746de45185ada5c4f43807653607d63ed8f6821b8ceb41bd9c1b'


def sources(path,root):
    archive=root/'local/round172/player-2959a823069b.zip'
    if hashlib.sha256(archive.read_bytes()).hexdigest()!=PARENT:
        raise ValueError('Wrong research source')
    with zipfile.ZipFile(archive) as z:
        ledger=json.loads(z.read('r172/manifest.json'))['files']
        z.extractall(path,sorted(ledger))
    if hashes(path)!=ledger:
        raise ValueError('Changed R172 sources')
    for name,changes in json.loads((HERE/'audition.json').read_bytes()).items():
        file=path/name
        lines=file.read_text().splitlines(True)
        for start,end,text in reversed(changes):
            lines[start:end]=[text]
        file.write_text(''.join(lines))
    shutil.copytree(HERE/'playing',path/'playing',ignore=shutil.ignore_patterns('__pycache__'))
    if fingerprint(hashes(path))!=AUDITION:
        raise ValueError('Failed to reconstruct the complete keyboard audition')


def stage(path,root):
    sources(path,root)
    debt.apply(path)
    dest=path/'r174'
    dest.mkdir()
    for name in ['case.js','spacing.py']:
        shutil.copyfile(HERE/name,dest/name)
    shutil.copytree(HERE/'pickup',dest/'pickup',ignore=shutil.ignore_patterns('__pycache__'))
    reader=path/'reader.py'
    for old,new in [('ContinuoNet R172','ContinuoNet R174'),('def round172(','def round174('),
                    (' = round172\n',' = round172 = round174\n'),
                    ('verified23 = verified172 =','verified23 = verified174 = verified172 ='),
                    ("model='R172'","model='R174'")]:
        edit(reader,old,new)
    for old in ("trace['model']!='R172'",'untreated R172 reference'):
        edit(path/'r024/strokes/strokes24.py',old,old.replace('172','174'))
    edit(reader,'@shared_grip.checked','''from r174 import spacing
from r174.pickup import entrance

@spacing.place
@entrance.perform
@shared_grip.checked''')
    for key,names in [('r071/respond71','reserve anchor'),('r122/speak122','before'),('r082/keep82','preserve'),
                      ('r083/intent83','division'),('play','_run'),('substitution15','solve')]:
        for j,name in enumerate(names.split()):
            prefix='from r174.pickup import policy as entry174\n\n' if j==0 else ''
            edit(path/(key+'.py'),'\ndef '+name+'(','\n'+prefix+'@entry174.dispatch\ndef '+name+'(')
    edit(path/'decisions.py','''    if plain168.active():
        return plain168.condition(sl,home,path[::-1],sequences,edges,alphas[0],graph,rng)
    if graph is not None:graph.extend((sequences,edges,alphas[0]))
    return path[::-1]''','''    from r174 import spacing
    chosen=path[::-1]
    opening=alphas[0]
    if plain168.active():
        literal=[]
        chosen=plain168.condition(sl,home,chosen,sequences,edges,opening,literal,rng)
        sequences,edges,opening=literal
    if spacing._enabled.get():
        return spacing.condition(sl,chosen,sequences,edges,opening,graph,rng,octaves)
    if graph is not None:graph.extend((sequences,edges,opening))
    return chosen''')
    for file in path.rglob('*.py'):
        compile(file.read_bytes(),str(file),'exec')


def build(root,out):
    player=seal(lambda p: stage(p,root),out,PARENT,'174')
    candidate=dict(source=player.name,parent=PARENT,checkpoint=fingerprint({
        k:v for k,v in hashes(player).items() if k!='r174/manifest.json'}),
        after_sha256=hashlib.sha256(player.with_suffix('.zip').read_bytes()).hexdigest())
    (out/'candidate.json').write_text(json.dumps(candidate,indent=2)+'\n')
    print(player)


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--root',type=Path,default=ROOT)
    cli.add_argument('--out',type=Path)
    a=cli.parse_args()
    build(a.root,a.out or a.root/'local/round174')
