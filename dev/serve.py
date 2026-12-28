"""Serve the site's ContinuoNet lab with a frozen local player. Never builds or writes the site."""
import argparse
import hashlib
import io
import json
import mimetypes
import re
import shutil
import subprocess
import tempfile
import threading
import urllib.request
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
LAB = '/labs/continuonet/'
VERSION = 'v314.0.8'
CDN = f'https://cdn.jsdelivr.net/pyodide/{VERSION}/full/'
RUNTIME = ROOT / 'local/checkpoint/runtime' / VERSION
DIGESTS = {
    'pyodide.mjs': '1bb8cc14f9405aaa7cd4e00c12edd0a8539de9cc026618d6ee5a9663f367dc70',
    'pyodide.asm.mjs': '22514b8be6980e28a02c8b1d6387ce8dfe666fc4edf8d547cff5dce29ff4d972',
    'pyodide-lock.json': '5dc2fc119108bc148c7457dc86e7675b5c87e1cafd420b9c34c1eaef7b36c010',
    'pyodide.asm.wasm': 'e14d49ceca9b4a0e274ea918f3a898de2d3880b6e5573a6cfe1a2267ecc70329',
    'python_stdlib.zip': '2bd3394a145bfbbe5bbc9d9d6ab9136abbb986c6fef6c142b3a2962227aa5c28',
    'numpy-2.4.6-cp314-cp314-pyemscripten_2026_0_wasm32.whl':
        'a292c1f5d7d8a2208cd5e94fc467604c131cabcd2fc14fed6eefde121e7fabdf',
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def fingerprint(files):
    return sha(json.dumps({k: sha(v) for k, v in files.items()}, sort_keys=True).encode())


def runtime(fetch):
    for name, expected in DIGESTS.items():
        path = RUNTIME / name
        data = path.read_bytes() if path.exists() else b''
        if sha(data) != expected:
            if not fetch:
                raise ValueError(f'Missing or changed {name}. Run with --fetch-runtime.')
            with urllib.request.urlopen(CDN + name, timeout=60) as response:
                data = response.read()
            if sha(data) != expected:
                raise ValueError(f'Unrecognized runtime bytes for {name}')
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        yield 'runtime/' + name, data


def read_tree(root, names):
    files = {}
    for name in sorted(names):
        path = root / name
        if path.resolve() != path or not path.is_file():
            raise ValueError(f'Expected a regular file at {path}')
        files[name] = path.read_bytes()
    return files


def manifest(player):
    paths=[path for path in player.glob('r[0-9][0-9][0-9]/manifest.json')
           if path.parent.name >= 'r023']
    if len(paths)>1:
        raise ValueError('Expected one research checkpoint')
    return paths[0].relative_to(player).as_posix() if paths else None


def player_archive(player, released):
    ledger=manifest(player)
    if ledger:
        # The unified player ships a complete import graph. Serve that exact
        # archive via the site's own worker. Never assemble a hybrid package.
        data = player.with_suffix('.zip').read_bytes()
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            meta = json.loads(z.read(ledger))
            names = set(meta['files']) | {ledger}
            if (meta.get('entry') != 'reader.round'+ledger[1:4] or len(names) != len(z.namelist())
                or names != set(z.namelist()) or 'bridge.py' in names
                or any(Path(n).is_absolute() or '..' in Path(n).parts for n in names)):
                raise ValueError('Unexpected unified player archive')
            content = read_tree(player, names)
            if any(z.read(k)!=v for k,v in content.items()):
                raise ValueError('Unified archive and directory disagree')
            del content[ledger]
            if fingerprint(content) != meta['sha256'] or {k:sha(v) for k,v in content.items()} != meta['files']:
                raise ValueError('Modified unified checkpoint')
            return data, len(names)
    # Match scripts/build-continuo.py. Require the released members and pick up new modules/weights.
    with zipfile.ZipFile(io.BytesIO(released)) as z:
        names = set(z.namelist())
    for pattern in ('*.py', 'models/*'):
        names.update(p.relative_to(player).as_posix() for p in player.glob(pattern)
                     if not p.name.startswith('.') and p.is_file())
    if 'bridge.py' in names:
        raise ValueError('The site owns bridge.py. Remove the colliding player module.')
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name, data in read_tree(player, names).items():
            info = zipfile.ZipInfo(name)
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, data)
    return buf.getvalue(), len(names)


def revision(root):
    result = subprocess.run(['git', '-C', root, 'rev-parse', 'HEAD'], capture_output=True, text=True)
    return result.stdout.strip() or None


def edit(files, name, before, after):
    text = files[name].decode()
    if text.count(before) != 1:
        raise ValueError(f'Site integration changed in {name}. Review {before!r}.')
    files[name] = text.replace(before, after).encode()


def trial_ui(files):
    """Keep research instruments out of the production checkout and reference players."""
    files['trial.js'] = (HERE/'trial.js').read_bytes()
    edit(files, 'index.html', '<div id="scroll" inert>',
         (HERE/'trial.html').read_text() + '<div id="scroll" inert>')
    edit(files, 'script.js', 'if (light.length) config.light = light;',
         """if (light.length) config.light = light;
  config.study = trialRequest(characterOf(of).genre);""")
    files['script.js'] += b"\nimport { trialRequest } from './settings.js';\n"
    # Preserve contact metadata without adding elements to the site's four-number wire format.
    edit(files, 'audio.js', '.map(([m, on, off, octave]) => [m, from + on, from + Math.min(off, cut), octave])',
         """.map(note => {
        const [m, on, off, octave] = note;
        return Object.assign([m, from + on, from + Math.min(off, cut), octave],
                             {contact: note.contact, offset: from});
      })""")
    edit(files, 'take.js', 'written[i].push({ m, on:', 'written[i].push({ m, hand: notes[from.note-1].contact?.hand, on:')
    edit(files, 'staff.js', 'x: px, to, step, sign: alter, past, m }) => {',
         'x: px, to, step, sign: alter, past, m, hand }) => {')
    edit(files, 'staff.js', 'const x = px / SPACE / SMALL, last = to / SPACE / SMALL, top = high(step);',
         """const low = hand === 'L', y = s => low ? (BASS / SPACE + STAFF - (s - MIDDLE) / 2) / SMALL : high(s);
    const x = px / SPACE / SMALL + (low ? 1.8 : 0), last = to / SPACE / SMALL, top = y(step);""")
    for first, bass, op in [(28,16,'>='), (40,28,'<=')]:
        edit(files, 'staff.js', f'for (let s = {first}; s {op} step;',
             f'for (let s = low ? {bass} : {first}; s {op} step;')
    files['staff.js'] = files['staff.js'].replace(b'printed(x - 0.3, high(s)', b'printed(x - 0.3, y(s)')
    edit(files, 'staff.js', 'data-key="${m}"', 'data-hand="${hand ?? \'unknown\'}" data-key="${m}"')


def case_response(files,player):
    """Only the new sealed keyboards include a shared pluck response."""
    script=player/'r174/case.js'
    if not script.is_file():
        return False
    anchor='    merge.connect(reverb).connect(this.out);'
    edit(files,'audio.js',anchor,anchor+'\n    caseResponse(c, this.input, this.out);')
    edit(files,'audio.js','export class Keyboard {',script.read_text().strip()+'\n\nexport class Keyboard {')
    if sha(files['audio.js'])!='b737365877a4995b436a929d993aeffd5da90ad2401051e9903ddfa6fa3f7c21':
        raise ValueError('Keyboard differs from the checked case response')
    return True


def score_transport(files, player, info, whole=True):
    """Use identical request formation and streaming on loopback and the site."""
    if whole:
        # Give the reader the actual repetitions and finish together. Bound startup
        # work by written bass positions. Larger and open-ended scores still stream.
        marker = 'function stretch(length, { left = piece.passes || Infinity, opening = false } = {}) {'
        edit(files, 'script.js', marker, marker + """
  if (opening && Number.isSafeInteger(left) && left > 1 && left <= 8 &&
      (left - 1) * body() + piece.notes.length <= 32) length = Infinity;""")
        info['wholeScoreLimit'] = 32
    if (player/'r029/join29.py').is_file():
        from sequence import transport
        transport(files,edit)
        if (player/'r174/pickup/entrance.py').is_file():
            edit(files,'bridge.py','light=sorted(light), projection=project)',
                 'light=sorted(light), projection=project, pickup_protected=bool(hands or silent))')
        info['transportBridge']=sha(files['bridge.py'])
    if (player/'r050/style50.py').is_file():
        # Forward the editor's existing genre through the shared worker configuration.
        edit(files, 'script.js', 'const { bpm, region, florid, timing, closing } = characterOf(of);',
             'const { bpm, region, florid, timing, closing, genre } = characterOf(of);')
        edit(files, 'script.js', 'instrument: of.instrument, bpm, timing, closing, school:',
             'instrument: of.instrument, bpm, timing, closing, style: genre, school:')
        info['styleInput']='characterOf.genre'
        # write() folds a marked finish into a single pass. Preserve its boundary
        # after figure conversion, with the same note and omission indices.
        edit(files, 'script.js', 'else if (finish) config.finish = finish;', """else if (finish) config.finish = finish;
  else if (of.finish && of.passes === 1 && of.notes.length > 1) {
    const split = text.lastIndexOf(' ');
    config.finish = text.slice(split + 1);
    config.text = text.slice(0, split).replace(/ [|]$/, '');
  }""")
        info['singlePassFinish']=True


# Original editor and licensed keyboard samples used by all research checkpoints.
# A site deployment must not silently change historical listening servers.
SITE_REFERENCE = 'c2603f072ae5e35807cb2b5ac4bce3f33c14dcbf'


def reference_files(site):
    data = subprocess.check_output(['git','-C',site,'archive','--format=zip',
                                    SITE_REFERENCE + ':public/labs/continuonet'])
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        return {n:archive.read(n) for n in archive.namelist() if not n.endswith('/')}


def editor(site):
    lab = site / 'public' / LAB.strip('/')
    if (lab/'release.json').is_file():
        return reference_files(site), SITE_REFERENCE
    files = read_tree(lab, [p.relative_to(lab).as_posix()
                            for pattern in ('*.js', 'index.html', 'preview.png', 'instrument.json',
                                            'bridge.py', 'player.zip', 'samples/*', 'margins/*')
                            for p in lab.glob(pattern) if p.is_file() and not p.name.startswith('.')])
    return files, revision(site)


def snapshot(site, player, temp, native=False, fetch=False, whole=False):
    files, site_revision = editor(site)
    info = dict(site=site_revision, ui=fingerprint(files), bridge=sha(files['bridge.py']),
                release=sha(files['player.zip']), source=player.name, checkout=revision(player))
    del files['sw.js']
    adapter = None
    if native:
        from native import Native
        if not (player / 'mr06/perform.py').is_file():
            raise ValueError('--native requires the complete native trial, including mr06/perform.py')
        folder = temp.resolve() / 'trial'
        if any(p.is_symlink() for p in player.rglob('*')):
            raise ValueError('Native trial must be self-contained, without symlinks')
        shutil.copytree(player, folder, ignore=shutil.ignore_patterns('__pycache__', '.*', '*.pyc'))
        contents = read_tree(folder, [p.relative_to(folder).as_posix()
                                      for p in folder.rglob('*') if p.is_file()])
        info.update(entry='reader.continuo', engine='Native Python', model=fingerprint(contents),
                    members=len(contents), adapter=sha((HERE / 'native.py').read_bytes()))
        if 'r022/manifest.json' in contents:
            meta = json.loads(contents.pop('r022/manifest.json'))
            if meta['sha256'] != fingerprint(contents) or meta['entry'] != 'reader.round022':
                raise ValueError('R022 bundle changed. Rebuild the package.')
            info.update(entry=meta['entry'], model=meta['sha256'], parent=meta['parent'])
        adapter = Native(folder, files.pop('bridge.py').decode())
        del files['player.zip']
        files['worker.js'] = (HERE / 'native-worker.js').read_bytes()
    else:
        if (player / 'mr06/perform.py').exists():
            raise ValueError('Native checkpoint detected. Use --native to run reader.continuo.')
        files['player.zip'], count = player_archive(player, files['player.zip'])
        info.update(entry='reader.chains', engine='Pyodide ' + VERSION, members=count,
                    model=sha(files['player.zip']))
        if ledger := manifest(player):
            info['checkpoint'] = json.loads((player/ledger).read_bytes())['sha256']
        files.update(runtime(fetch))
        size = len(files['player.zip'])
        edit(files, 'parts.js', "'player.zip': [2320701, 2320701]", f"'player.zip': [{size}, {size}]")
    edit(files, 'parts.js', repr(CDN), "new URL('./runtime/', import.meta.url).href")
    edit(files, 'index.html', '<link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin>', '')
    if (player/'r115/upbeat115.py').is_file():
        from upbeat import notation
        notation(files, edit)
        info['upbeat']=True
    if case_response(files,player):
        info['keyboard']=sha(files['audio.js'])
    original = {k:files[k] for k in ('index.html','staff.js','take.js','audio.js','players.js')}
    edit(files, 'index.html', '<title>', '<title>Local · ')
    edit(files, 'index.html', '<a href="/labs">labs</a>',
         '<button id="local" popovertarget="checkpoint">Local</button>')
    edit(files, 'index.html', '</body>', (HERE / 'checkpoint.html').read_text() + '</body>')
    # Preserve the lab's editor, drawing, audio clock and player. Observe the successful job at join time.
    files['checkpoint.js'] = (HERE / 'checkpoint.js').read_bytes()
    def replace_function(start, replacement):
        script = files['script.js'].decode()
        pos = script.index(start)
        edit(files, 'script.js', script[pos:script.index('\n}', pos) + 2], replacement)

    replace_function('async function settle() {', 'function settle() {}')
    edit(files, 'script.js', 'const fresh = () =>', """import { fixedSeed } from './checkpoint.js';
const fresh = () => (piece.passes === 1 && fixedSeed) ||""")
    edit(files, 'script.js', "const SHORTEN = 'https://seb-feed.cbassuarez.workers.dev/api/continuonet', NUMBERS",
         'const NUMBERS')
    replace_function('async function shorten(query) {', """async function shorten(query) {
  return location.href.split('#')[0] + '#' + query;
}""")
    score_transport(files, player, info, whole)
    original['script.js'] = files['script.js']
    edit(original, 'script.js', "import { fixedSeed } from './checkpoint.js';",
         """const requestedSeed = Number(new URLSearchParams(location.search).get('seed'));
const fixedSeed = Number.isInteger(requestedSeed) && requestedSeed > 0 && requestedSeed <= 999999 ? requestedSeed : null;""")
    edit(files, 'script.js', "'The next playing will be different. '",
         "fixedSeed && piece.passes === 1 ? 'Play uses the same seed. ' : 'The next playing will be different. '")
    edit(files, 'script.js', "'The upper staff shows the chords the player has chosen. Each playing chooses again.'",
         """'The upper staff shows the chords the player has chosen. ' +
      (fixedSeed && piece.passes === 1 ? 'The shaded note follows the bass.' : 'Each playing chooses again.')""")
    edit(files, 'players.js', 'job.settle(data.result);', """if (data.result?.notes) data.result.input = job.message.config;
      if (data.result?.error) window.dispatchEvent(new CustomEvent('player-error', {detail: data.result.error}));
      job.settle(data.result);""")
    # Version the native endpoint. An old tab cannot request notes from a replacement checkpoint.
    if info['entry'] == 'reader.round022':
        files['settings.js'] = (HERE/'settings.js').read_bytes()
        original['script.js'] += b"\nimport { trialRequest } from './settings.js';\n"
        edit(original, 'script.js', 'if (light.length) config.light = light;',
             'if (light.length) config.light = light;\n  config.study = trialRequest(characterOf(of).genre);')
        trial_ui(files)
    files.update({'plain/' + name: content for name, content in original.items()})
    info['session'] = fingerprint(files | {'identity': json.dumps(info, sort_keys=True).encode()})
    if native:
        edit(files, 'worker.js', 'NATIVE_ENDPOINT', '/api/' + info['session'])
    files['checkpoint.json'] = json.dumps(info, indent=2).encode()
    return files, adapter, info


def replay_links(path, info):
    """Only same-origin saved performances from this checkpoint. No live generation."""
    if not path:
        return {}
    bank=json.loads(path.read_bytes())
    if not info.get('checkpoint') or bank['checkpoint']!=info['checkpoint']:
        raise ValueError('The saved performances belong to a different model')
    links={}
    for name,fragment in bank['takes'].items():
        if not re.fullmatch(r'[a-z0-9-]+', name) or not re.fullmatch(r'[A-Za-z0-9%*.=&_+-]+',fragment):
            raise ValueError('Invalid local audition fragment')
        links['/listen/'+name]=LAB+'#'+fragment
    return links


class Server(ThreadingHTTPServer):
    # A lab load starts three workers alongside a burst of sample requests.
    request_queue_size = 128
    links = {}

    def handle_error(self, request, client_address):
        import sys
        if not isinstance(sys.exception(), (BrokenPipeError, ConnectionResetError)):
            super().handle_error(request, client_address)


class Handler(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    timeout = 30

    def log_message(self, *args):
        pass

    def reply(self, status=200, body=b'', content='text/plain', redirect=None):
        self.send_response(status)
        self.send_header('Content-Type', content)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Cross-Origin-Resource-Policy', 'same-origin')
        self.send_header('Content-Security-Policy', "default-src 'self' blob: data:; connect-src 'self'; "
                         "script-src 'self' 'unsafe-inline' 'wasm-unsafe-eval' 'unsafe-eval' blob:; "
                         "style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'")
        if redirect:
            self.send_header('Location', redirect)
        self.end_headers()
        if self.command != 'HEAD':
            self.wfile.write(body)

    def do_GET(self):
        if self.headers.get('Host') != self.server.host:
            return self.reply(403)
        url = urlsplit(self.path)
        if url.path == '/favicon.ico':
            return self.reply(204)
        if url.path in self.server.links:
            return self.reply(302, redirect=self.server.links[url.path])
        if url.path in ('/', LAB[:-1]):
            return self.reply(302, redirect=LAB + ('?' + url.query if url.query else ''))
        prefix = next((p for p in (LAB,'/debug/') if url.path.startswith(p)), None)
        if not prefix:
            return self.reply(404)
        name = url.path[len(prefix):] or 'index.html'
        data = self.server.files.get(name)
        if prefix == LAB:
            data = self.server.files.get('plain/' + name, data)
        if data is None:
            return self.reply(404)
        mime = mimetypes.guess_type(name)[0] or 'application/octet-stream'
        return self.reply(200, data, mime)

    do_HEAD = do_GET

    def do_POST(self):
        self.close_connection = True
        if not self.server.adapter or self.path != '/api/' + self.server.info['session']:
            return self.reply(404)
        if (self.headers.get('Host') != self.server.host or
                self.headers.get('Origin') != 'http://' + self.server.host or
                self.headers.get('Content-Type') != 'application/json'):
            return self.reply(403)
        try:
            length = int(self.headers['Content-Length'])
            if not 0 < length <= 65536:
                return self.reply(413)
            message = json.loads(self.rfile.read(length))
            with self.server.slots:
                result = self.server.adapter.request(message)
            return self.reply(200, json.dumps(result, allow_nan=False).encode(), 'application/json')
        except (ValueError, TypeError, KeyError):
            return self.reply(400)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--site', type=Path, default=ROOT.parent / 'cbassuarez.github.io')
    parser.add_argument('--player', type=Path, default=ROOT / 'player')
    parser.add_argument('--port', type=int, default=8765)
    parser.add_argument('--takes', type=Path, help='local saved performance links for this model')
    parser.add_argument('--fetch-runtime', action='store_true', help='download missing pinned runtime files')
    parser.add_argument('--native', action='store_true', help='use the trial reader.continuo subprocess')
    parser.add_argument('--whole', action='store_true', help='plan counted scores up to 32 bass positions together')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        try:
            files, adapter, info = snapshot(args.site.resolve(), args.player.resolve(),
                                            Path(tmp), args.native, args.fetch_runtime, args.whole)
        except (OSError, ValueError) as exc:
            parser.error(str(exc))
        with Server(('127.0.0.1', args.port), Handler) as server:
            server.host = '127.0.0.1:' + str(server.server_port)
            server.links = replay_links(args.takes,info)
            server.files, server.adapter, server.info = files, adapter, info
            server.slots = threading.BoundedSemaphore(2)
            print(f"http://{server.host}{LAB}  {info['entry']}  {info['model']}", flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass


if __name__ == '__main__':
    main()
