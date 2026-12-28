"""Serve the reviewed keyboard release locally, with offline Python and local links."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE),str(HERE.parent/'dev')]
import serve


def stage(lab, model, *, fetch=False):
    root = lab/'public/labs/continuonet'
    meta = json.loads((root/'release.json').read_bytes())
    expected = dict(line.split('  ',1)[::-1] for line in (model/'SHA256SUMS').read_text().splitlines())
    for name,digest in expected.items():
        if Path(name).name != name or sha256((model/name).read_bytes()).hexdigest()!=digest:
            raise ValueError('Changed model package member')
    files = serve.read_tree(root,[p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()])
    if meta['archive']!=expected['player.zip'] or files['player.zip']!=(model/'player.zip').read_bytes():
        raise ValueError('Different archive for the model and the site')
    for name,digest in meta['assets'].items():
        if serve.sha(files[name])!=digest:
            raise ValueError('Changed site asset '+name)
    # Prevent a service worker from replacing a review session or serving it
    # once the user has closed this server. All playback inputs stay sealed.
    del files['sw.js']
    del files['release.json']
    files.update(serve.runtime(fetch))
    edit=serve.edit
    edit(files,'parts.js',repr(serve.CDN),"new URL('./runtime/', import.meta.url).href")
    edit(files,'index.html','<link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin>','')
    edit(files,'index.html','<title>','<title>'+meta['name']+' · Local preview · ')
    edit(files,'index.html',f'href="{meta["model"]}"','href="./model-card.txt"')
    files['model-card.txt']=(model/'README.md').read_bytes()
    edit(files,'script.js',"const SHORTEN = 'https://seb-feed.cbassuarez.workers.dev/api/continuonet', NUMBERS",
         'const NUMBERS')
    for start,body in [('async function settle() {','function settle() {}'),
                       ('async function shorten(query) {',"""async function shorten(query) {
  return location.href.split('#')[0] + '#' + query;
}""")]:
        text=files['script.js'].decode()
        edit(files,'script.js',text[text.index(start):text.index('\n}',text.index(start))+2],body)
    files['checkpoint.json']=json.dumps(dict(name=meta['name'],model=meta['archive'],
        checkpoint=meta['checkpoint'],entry='reader.chains',session=serve.fingerprint(files)),indent=2).encode()
    return files,meta


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--lab',required=True,type=Path)
    cli.add_argument('--model',required=True,type=Path)
    cli.add_argument('--port',type=int,default=8862)
    cli.add_argument('--fetch-runtime',action='store_true')
    cli.add_argument('--check',action='store_true')
    args=cli.parse_args()
    files,meta=stage(args.lab.resolve(),args.model.resolve(),fetch=args.fetch_runtime)
    if args.check:
        print(meta['name'],meta['archive'],len(files))
    else:
        with serve.Server(('127.0.0.1',args.port),serve.Handler) as server:
            server.host=f'127.0.0.1:{server.server_port}'
            server.files,server.info,server.adapter=files,meta,None
            print(f"http://{server.host}{serve.LAB}",meta['name'],meta['archive'],flush=True)
            server.serve_forever()
