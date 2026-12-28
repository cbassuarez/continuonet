"""Stage the lab from its original editor. Never edit or deploy the site."""
import argparse
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'dev'), str(ROOT/'release')]
import editor
import serve
import upbeat
from versions import public_version
from practice import portable


def adapter(files, player):
    info={}
    original_audio = files['audio.js']
    serve.case_response(files,player)
    upbeat.notation(files,serve.edit)
    serve.score_transport(files,player,info,whole=True)
    portable.install(files,serve.edit,recall=(player/'r167/named167.py').is_file())
    if not (player/'r174/case.js').is_file() and files['audio.js'] != original_audio:
        raise ValueError('Unexpected change to audio.js')
    editor.install(files,serve.edit)
    return info


def assemble(site, player, repo):
    original = serve.reference_files(site)
    files = original.copy()
    archive, members = serve.player_archive(player, b'')
    manifest = json.loads((player/serve.manifest(player)).read_bytes())
    files['player.zip'] = archive
    files['LICENSE-APACHE-2.0.txt'] = (ROOT/'LICENSE').read_bytes()
    adapter(files,player)
    edit = serve.edit
    size = len(archive)
    edit(files,'parts.js',"'player.zip': [2320701, 2320701]",f"'player.zip': [{size}, {size}]")
    edit(files,'index.html','with <a href="https://github.com/cbassuarez/continuo/blob/main/player/SOURCES.md">',
         f'with a <a href="https://huggingface.co/{repo}">model card</a> and <a href="https://github.com/cbassuarez/continuonet/blob/main/player/SOURCES.md">')
    edit(files, 'index.html', "The player's models are shared for noncommercial use, and the credits list the other scores and recordings behind them.",
         'Original ContinuoNet code is licensed under <a href="./LICENSE-APACHE-2.0.txt">Apache 2.0</a>. The ACoRD-derived keyboard models and demonstrations are for noncommercial use.')
    edit(files,'index.html','<link rel="modulepreload" href="./presets.js">',
         '<link rel="modulepreload" href="./presets.js">\n  <link rel="modulepreload" href="./form.js">\n  <link rel="modulepreload" href="./source.js">')
    edit(files,'early.js',"at('bridge.py'), at('instrument.json')",
         "at('bridge.py'), at('organ_return.py'), at('source.css'), at('instrument.json')")
    # Pin all changed modules including transitive importers. An older page
    # must never run its worker with a different reader or transport.
    edit(files,'worker.js',"String(request[0]?.url ?? request[0]).split('/').pop()",
         "new URL(request[0]?.url ?? request[0], self.location).pathname.split('/').pop()")
    edit(files,'worker.js',"  py.unpackArchive(await (await archive).arrayBuffer(), 'zip', { extractDir: '/player' });",
         """  const bytes = await (await archive).arrayBuffer();
  const digest = new Uint8Array(await crypto.subtle.digest('SHA-256', bytes));
  const hash = Array.from(digest, n => n.toString(16).padStart(2, '0')).join('');
  if (hash !== '""" + serve.sha(archive) + """') throw new Error('Wrong ContinuoNet archive');
  py.unpackArchive(bytes, 'zip', { extractDir: '/player' });""")
    edit(files,'sw.js','{ ignoreSearch: true }',"{ ignoreSearch: request.mode === 'navigate' }")
    key = serve.fingerprint(files)[:12]
    versioned = {k for k,v in files.items() if v != original.get(k)} - {'sw.js','index.html'}
    versioned.update({'players.js','address.js','take.js','explain.js'})
    def version(match):
        name=match[2]
        return match[1] + name + '?v=' + key if name in versioned else match[0]
    links = re.compile(r"""(\./)([a-z_]+\.(?:js|css|zip|py))(?:\?v=\d+)?(?=['"])""")
    for name in ('index.html',*(k for k in files if k.endswith('.js'))):
        text = links.sub(version,files[name].decode())
        if name in ('script.js','early.js'):
            for k in versioned:
                text = text.replace(repr(k), repr(k+'?v='+key))
        files[name] = text.encode()
    # The HTML is revalidated at navigation. A release label must not change
    # the cache keys for an already deployed set of modules.
    release_version = public_version(manifest['name'], serve.sha(archive))
    if release_version:
        tag = 'v' + release_version
        product, checkpoint = manifest['name'].rsplit(' ', 1)
        label = f'{product} {release_version} ({checkpoint})'
        edit(files, 'index.html', '<a href="https://github.com/cbassuarez/continuo">ContinuoNet</a>',
             f'<a href="https://github.com/cbassuarez/continuonet/tree/{tag}">{label}</a>')
        edit(files, 'index.html', 'continuonet/blob/main/player/SOURCES.md',
             f'continuonet/blob/{tag}/player/SOURCES.md')
    # Smoke checks against the actual worker and player, independent of the
    # static output writer. No local examples, diagnostic routes or feedback.
    for name,raw in files.items():
        if name.endswith(('.js','.html','.py','.css')):
            for token in (b'127.0.0.1',b'/api/training',b'fixedSeed',b'checkpoint.js',b'./training/'):
                if token in raw:
                    raise ValueError(f'Unexpected local code in {name}')
    for k in ('instrument.json','preview.png'):
        if files[k] != original[k]:
            raise ValueError(f'Unexpected change to {k}')
    assets={k:serve.sha(v) for k,v in sorted(files.items()) if v!=original.get(k)}
    release = dict(name=manifest['name'],checkpoint=manifest['sha256'],archive=serve.sha(archive),
                   model='https://huggingface.co/'+repo,editor=serve.SITE_REFERENCE,
                   bytes=size,members=members,version=key,assets=assets)
    if release_version:
        release['releaseVersion'] = release_version
    files['release.json'] = (json.dumps(release,indent=2)+'\n').encode()
    return files,release


def stage(files, out):
    if out.exists() and any(out.iterdir()):
        raise ValueError('Use an empty staging directory')
    lab = out/'public/labs/continuonet'
    for k,v in files.items():
        path = lab/k
        path.parent.mkdir(exist_ok=True,parents=True)
        path.write_bytes(v)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--site',type=Path,default=ROOT.parent/'cbassuarez.github.io')
    cli.add_argument('--player',type=Path,required=True)
    cli.add_argument('--out',type=Path,required=True)
    cli.add_argument('--repo',default='cbassuarez/ContinuoNet')
    args=cli.parse_args()
    if not re.fullmatch(r'[\w.-]+/[\w.-]+',args.repo):
        cli.error('Expected owner/model')
    files,meta=assemble(args.site.resolve(),args.player.resolve(),args.repo)
    stage(files,args.out.resolve())
    print(json.dumps(meta,indent=2))
