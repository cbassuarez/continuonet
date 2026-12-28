"""Local-only human annotation layer on the ordinary ContinuoNet player."""
import argparse
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(HERE.parent)]
import serve
import store
import note_patch
from practice import portable


def install(files, info):
    # Restrict training to this server's regular lab. The debug export and
    # public site are independent of it. Read the same winning worker input.
    for name in ('map.mjs', 'ui.mjs', 'ui.css', 'session.mjs', 'position.mjs'):
        files['training/' + name] = (HERE / name).read_bytes()
    serve.edit(files, 'plain/index.html', '</head>',
               '<link rel="stylesheet" href="./training/ui.css">\n</head>')
    serve.edit(files, 'plain/index.html', '<title>', '<title>Train locally · ')
    serve.edit(files, 'plain/players.js', 'job.settle(data.result);', """
      if (data.result?.notes) data.result.input = job.message.config;
      job.settle(data.result);""")

    def insert(anchor, code):
        serve.edit(files, 'plain/script.js', anchor, anchor + '\n' + code)

    insert("const $ = (id) => document.getElementById(id);", """
import { training } from './training/session.mjs';
import { retrace, cue } from './training/position.mjs';
import { upbeat } from './music.js';
const trainer = training({
  restore(saved, column) {
    halt();
    piece = structuredClone(saved);
    selected = column;
    show();
    changed({ opened: true });
  },
  replay, play,
  showPosition(run, at) {
    written = [];
    retrace(strike, written, {bass:-1,note:0}, run, piece, at);
    draw({follow:true});
    inscribe();
    transport();
  },
  showRound(run, number) {
    const bass = run.bass.filter(b => b[2] === number);
    if (!bass.length) return;
    const start = bass[0][0], length = run.rounds[number] ?? run.length;
    const limit = Math.min(run.heardUntil, length);
    const notes = run.notes.filter(n => n[1] >= start && n[1] < length);
    const from = { bass: -1, note: 0 };
    written = [];
    for (const [t] of bass.slice(1)) {
      if (t > limit) break;
      strike(written, from, {notes,bass,length,now:t-.021}, piece);
    }
    if (limit >= start) strike(written, from, {notes,bass,length,now:limit}, piece);
    inscribe();
  },
});""")
    # Record the round at the exact moment strike() replaces a column. A
    # repeat only clears its first column. Later ink can be one pass older.
    serve.edit(files, 'plain/take.js', '    written[i] = [];',
               '    written[i] = []; written[i].round = bass[from.bass][2];')
    serve.edit(files, 'plain/script.js', 'function inscribe() {',
               'function inscribe() { trainer.inscribed(written);')
    insert("  $('lines').innerHTML = handStaff(piece, image);", "  trainer.draw(image);")
    insert("function changed({ hear = false, record = true, opened = false } = {}) {\n  halt();",
           "  trainer.clear();")
    insert("document.addEventListener('keydown', (e) => {",
           "  if (e.target.closest('#training')) return;")
    # During review the figure palette has no layout box. Its SVG previews
    # are sized again by the normal redraw when the editor reopens.
    insert('function paint() {', "  if (!$('choices').clientWidth) return;")
    insert("  mine.add(reading, options);",
           "  trainer.join(mine, reading, options, piece, upbeat(piece), whole?.name);")
    insert("    mine.add(take, { count: body(), rounds: take.rounds, last: true });",
           "    trainer.listen(mine, take, piece, body(), upbeat(piece), whole?.name);")
    # Keep the complete take and note indices when resuming part way through.
    serve.edit(files, 'plain/script.js', '    mine.add(take,', '    cue(mine, take);\n    mine.add(take,')
    insert('  const from = { bass: -1, note: 0 }, mine = performance;', """
  if (mine.resumeAt) {
    written = [];
    retrace(strike, written, from, mine, piece, mine.resumeAt);
    inscribe();
    if (mine.shown >= 0) mine.onBass(mine.bass[mine.shown][1], mine.bass[mine.shown][2]);
  } else {""")
    serve.edit(files, 'plain/script.js',
               '  const step = () => { if (performance !== mine) return; struck(from);',
               '  }\n  const step = () => { if (performance !== mine) return; struck(from);')
    insert("  label('play', on ? 'pause' : 'play', on ? 'Pause' : 'Play');",
           "  if (!performance && !busy && trainer.canResume()) label('play','play','Resume');")
    insert("async function toggle() {",
           "  if (opened && !performance && !busy && trainer.canResume()) return trainer.resume();")
    # The two paths both stop via Performance.stop, including explicit halt.
    serve.edit(files, 'plain/audio.js', '    clearInterval(this.timer);',
               "    clearInterval(this.timer);\n    this.trainingStop?.();")
    files['training/selection.mjs'] = (HERE/'selection.mjs').read_bytes()
    note_patch.install(files, serve.edit)
    info.update(lasso=True, training=True, bridge=serve.sha(files['bridge.py']))
    info['session'] = serve.fingerprint({k:v for k,v in files.items() if k != 'checkpoint.json'})
    files['checkpoint.json'] = json.dumps(info, indent=2).encode()


class Local(serve.Handler):
    def do_GET(self):
        if not store.handle(self):
            super().do_GET()

    def do_POST(self):
        if not store.handle(self):
            super().do_POST()


def preserve(directory, files, info):
    # Keep the code which produced a label after a subsequent reader update.
    path = directory/'adapters'/info['session']
    path.mkdir(parents=True, mode=0o700, exist_ok=True)
    for source in ('checkpoint.json','bridge.py','organ_return.py','plain/audio.js','training/map.mjs'):
        dest = path/Path(source).name
        if dest.exists():
            saved = dest.read_bytes()
            if saved == files[source]:
                continue
            if source == 'checkpoint.json':
                # The UI and session hashes cover the original and served bytes.
                # An unrelated commit in either checkout can change only its
                # descriptive revision. Keep the collection-time manifest.
                pinned = json.loads(saved)
                revisions = {k: pinned[k] for k in ('checkout', 'site')
                             if k in pinned and k in info}
                if revisions and pinned == dict(info, **revisions):
                    info.update(pinned)
                    files[source] = saved
                    continue
            raise ValueError('Changed annotation adapter ' + source)
        else:
            dest.write_bytes(files[source])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--player', type=Path, required=True)
    p.add_argument('--site', type=Path, default=ROOT.parent / 'cbassuarez.github.io')
    p.add_argument('--port', type=int, default=8864)
    p.add_argument('--data', type=Path, default=store.DEFAULT)
    p.add_argument('--fetch-runtime', action='store_true')
    args = p.parse_args()
    with TemporaryDirectory() as tmp:
        files, adapter, info = serve.snapshot(args.site.resolve(), args.player.resolve(), Path(tmp),
                                              fetch=args.fetch_runtime, whole=True)
        if not info.get('checkpoint'):
            p.error('Expected a sealed research player')
        portable.install(files, serve.edit, recall=(args.player/'r167/named167.py').is_file())
        install(files, info)
        with serve.Server(('127.0.0.1', args.port), Local) as server:
            server.host = f'127.0.0.1:{server.server_port}'
            server.files, server.info, server.adapter = files, info, adapter
            server.training_dir = args.data.resolve()
            preserve(server.training_dir,files,info)
            print(f"http://{server.host}{serve.LAB}  {info['checkpoint']}  {server.training_dir}", flush=True)
            server.serve_forever()


if __name__ == '__main__':
    main()
