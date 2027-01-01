"""Make and locally validate a small Hugging Face model folder. No upload."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import sys
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0,str(HERE))
from example import smoke
from versions import public_version


def require(ok, message):
    if not ok:
        raise ValueError(message)


def source_index(archive):
    # These relative references resolve in the unpacked archive. On the Hub
    # name the actual internal files instead of linking outside the package.
    raw = archive.read('SOURCES.md').decode()
    def reference(match):
        label,name = match.groups()
        if re.match(r'^[a-zA-Z]+:|^#',name) or name=='ACoRD-LICENSE.txt':
            return match[0]
        if name not in archive.namelist():
            raise ValueError('Missing credit '+name)
        return f'{label} (`{name}`)'
    text = re.sub(r'\[([^]\n]+)\]\(([^)]+)\)',reference,raw)
    return ('File names below are paths inside [the player archive](./player.zip). '
            'Unpack it to follow the original links in SOURCES.md.\n\n'+text).encode()


def prepare(player, lab, comparison, out, posttrain, video=None):
    archive = player.with_suffix('.zip')
    meta = json.loads((lab/'public/labs/continuonet/release.json').read_bytes())
    fingerprint = sha256(archive.read_bytes()).hexdigest()
    require(meta['archive']==fingerprint and archive.read_bytes()==(lab/'public/labs/continuonet/player.zip').read_bytes(),
            'Site and model archives differ')
    for name,digest in meta['assets'].items():
        path = lab/'public/labs/continuonet'/name
        require(sha256(path.read_bytes()).hexdigest()==digest, 'Lab has changed: '+name)
    version = public_version(meta['name'], fingerprint)
    require(meta.get('releaseVersion') == version, 'Site and package release versions differ')
    rows = json.loads(comparison.read_bytes())
    require(rows and {(r['instrument']) for r in rows}=={'harpsichord','organ'}, 'Missing keyboard')
    require(len({(r['instrument'],r['seed']) for r in rows})==len(rows), 'Duplicate comparison')
    require(len(rows)==2*len({r['seed'] for r in rows}), 'Missing paired seed')
    require(all(r['adapter']==meta['assets']['bridge.py'] and r['archive']==fingerprint and r['requests']==39 and not r['different'] and
                r['same_adapter'] and r['replay'] for r in rows), 'Unverified packaging change')
    require(all(r['played']>0 and r['played']+len(set(r['refused']))==r['requests'] for r in rows),
            'Invalid refusal count')
    for kind in ('harpsichord','organ'):
        failures=[set(r['refused']) for r in rows if r['instrument']==kind]
        require(not set.intersection(*failures),'A preset never played')
    with zipfile.ZipFile(archive) as z:
        ledger = json.loads(z.read(next(n for n in z.namelist() if n.endswith('/manifest.json') and n.count('/')==1)))
        require(ledger['sha256']==meta['checkpoint'] and ledger['name']==meta['name'],'Wrong contents fingerprint')
        require(len(z.namelist())==1+len(ledger['files']), 'Unexpected member')
        require(all(sha256(z.read(k)).hexdigest()==v for k,v in ledger['files'].items()),'Invalid member')
        require(all(r['parent']==ledger['parent_zip'] for r in rows),'Wrong comparison parent')
        require('exercises.json' not in z.namelist() and 'expect06.json' not in z.namelist(),'Unexpected study')
        texts={'SOURCES.md':source_index(z),'ACoRD-LICENSE.txt':z.read('ACoRD-LICENSE.txt'),
               'TAVERN-LICENSE.txt':z.read('studies/repeats/tavern/LICENSE')}
    example = smoke(archive)
    n = sum(r['requests'] for r in rows)
    keys = sum(r['keys'] for r in rows)
    seeds = ', '.join(map(str,sorted({r['seed'] for r in rows})))
    played=sum(r['played'] for r in rows)
    refusals=[f"{name} on {r['instrument']} (seed {r['seed']})" for r in rows for name in r['refused']]
    parent_name = 'R183 version 1.0.0' if version == '1.0.1' else 'its research parent'
    tests = (f'The packaged reader and {parent_name} agreed on all {n} requests covering 39 presets '
             f'on both keyboards with seeds {seeds}. The {played} successful readings had identical scheduled '
             f'keys and timings ({keys:,} contacts), and all passed the 5 ms saved replay check. ')
    if refusals:
        tests += 'Both readers declined ' + ', '.join(refusals) + '. '
    tests += 'These paired software tests measure packaging fidelity.'
    card = (HERE/'CARD.md').read_text()
    demo = "[Hear four variations on Bach’s Passacaglia in C minor, BWV 582](https://github.com/cbassuarez/continuonet#continuonet). The project README links to the saved organ performance and shows how each variation opens."
    demo_credits = ''
    if video is not None:
        # Only the public, reviewed screen recording belongs in this model folder.
        require(meta['name']=='ContinuoNet R183', 'The video belongs to R183')
        data = video.read_bytes()
        require(sha256(data).hexdigest()=='66453f0ccdf2969416d431e10cf720bf6cb9c831280b778dda833acf9619ad38', 'Unverified screen recording')
        texts['passacaglia-r183.mp4'] = data
        demo, credit = (HERE/'PASSACAGLIA.md').read_text().strip().rsplit('\n\n',1)
        demo = demo.replace('{HUB}',meta['model'])
        demo_credits = credit+'\n\n'
    card = card.replace('{DEMO}',demo).replace('{DEMO_CREDITS}',demo_credits)
    card = card.replace('{VERSION}', ' '+version if version else '')
    for mark,value in {'ROUND':meta['name'].split(' R')[1],'CHECKS':tests,'POSTTRAIN':posttrain,
                       'CONTACTS':str(example['contacts']),'MIDI':example['midi']}.items():
        require('{'+mark+'}' in card, 'Missing model card field')
        card = card.replace('{'+mark+'}',value)
    require(not out.exists() or not any(out.iterdir()),'Use a new empty output directory')
    out.mkdir(parents=True,exist_ok=True)
    (out/'README.md').write_text(card)
    for name,raw in texts.items():
        (out/name).write_bytes(raw)
    shutil.copyfile(HERE/'example.py',out/'example.py')
    credits = {'score-credits.json': 'pretrain/round074/credits.json',
               'pulse-editions.json': 'pretrain/round098/editions.json',
               'dance-editions.json': 'pretrain/round056/dance/editions.json',
               'LICENSE-APACHE-2.0.txt': 'LICENSE'}
    for name, src in credits.items():
        shutil.copyfile(ROOT/src, out/name)
    terms = (HERE/'LICENSE.md').read_text()
    targets = {**credits, 'TAVERN-LICENSE.txt': 'player/studies/repeats/tavern/LICENSE',
               'ACoRD-LICENSE.txt': 'player/ACoRD-LICENSE.txt', 'SOURCES.md': 'player/SOURCES.md'}
    for name, src in targets.items():
        terms = terms.replace(f'](../{src})', f'](./{name})')
    require('](../' not in terms, 'Unresolved license reference')
    (out/'LICENSE.md').write_text(terms)
    shutil.copyfile(archive,out/'player.zip')
    evaluation = dict(name=meta['name'],archive=fingerprint,checkpoint=meta['checkpoint'],
                      example=example,comparisons=rows)
    if version:
        evaluation['releaseVersion'] = version
    (out/'evaluation.json').write_text(json.dumps(evaluation,indent=2)+'\n')
    (out/'SHA256SUMS').write_text(''.join(f'{sha256(p.read_bytes()).hexdigest()}  {p.name}\n'
                                           for p in sorted(out.iterdir())))
    print(meta['name'],n,keys,example,fingerprint)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for key in ('player','lab','comparison','out','study'):
        cli.add_argument('--'+key,type=Path,required=True)
    cli.add_argument('--video',type=Path,help='Include the verified R183 Passacaglia recording')
    args=cli.parse_args()
    prepare(args.player,args.lab,args.comparison,args.out,args.study.read_text().strip(),args.video)
