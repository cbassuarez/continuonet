"""Preset and strain adapter for the existing keyboard player.

Pass a byte dictionary with native sequence.transport, upbeat.notation,
style and single-pass finish handling already installed. No network or disk writes.
"""
from pathlib import Path

if __package__:
    from . import form_patch, source_patch, upbeat_bridge
else:
    import form_patch, source_patch, upbeat_bridge

HERE = Path(__file__).resolve().parent
SOURCES = ('portable.py','form_patch.py','form.js','form_bridge.py','organ_return.py',
           'upbeat_bridge.py','source_patch.py','source.js','source.css',
           'presets.js','pickup_dances.js','courante.js')


def _install_recall(files,edit):
    """Supply R167 with the last performance of each named strain.

    The immediate incoming hand is still needed for fingering and timing.
    Keep it intact even when a different strain is about to return.
    """
    def change(before,after):
        edit(files,'bridge.py',before,after)
    change('def _remember(after, archive, label, next_label, score, terminal=None):',
           'def _remember(after, archive, label, next_label, score, terminal=None, *, recall):')
    change("    outgoing['strains'] = {'score': score, 'heard': dict(archive)}", """
    start = body['starts'][-1]
    hand = body['physical']
    ticks = hand['cut'] - start
    keys = sorted([r['tick'] - start, r['pitch']] for r in hand['rows']
                  if r['track'] == 2 and start <= r['tick'] < hand['cut'])
    recall[label] = dict(ticks=ticks, keys=keys)
    outgoing['strains'] = dict(score=score, heard=dict(archive),
                               focus=next_label, recall=dict(recall))""")
    change('    archive = {}\n    if after:', '    archive, recall = {}, {}\n    if after:')
    change("        archive = dict(stored['heard'])", """        archive = dict(stored['heard'])
        require(stored.get('focus') == path[0][0] and type(stored.get('recall')) is dict
                and set(stored['recall']) == set(archive), 'Incomplete named contacts')
        recall = dict(stored['recall'])""")
    change('after = _remember(after, archive, name, following, score, terminal)',
           'after = _remember(after, archive, name, following, score, terminal, recall=recall)')


def install(files,edit,*,recall=False):
    if (b'def schedule(p):' not in files['bridge.py'] or
            b'export function upbeat(' not in files['music.js'] or
            b'style: genre' not in files['script.js'] or
            b'config.finish = text.slice(' not in files['script.js']):
        raise ValueError('Requires the shared transport, pickup, style and finish adapters first')
    # Prepare the complete delta before replacing a caller's snapshot.
    work = files.copy()
    work['presets.js'] = b'\n'.join((HERE/name).read_bytes() for name in SOURCES[-3:])
    form_patch.install(work,edit)
    upbeat_bridge.install(work,edit)
    if recall:
        _install_recall(work,edit)
    edit(work,'form.js',"sections[k]).join(' | ')", "sections[k]).join(preset.form.pickup ? ' ' : ' | ')")
    source_patch.install(work,edit)
    # The site prefetches the page's own resources. The worker also imports
    # a Python module that the page resource timing API cannot see.
    parts = "['worker.js', 'bridge.py', 'player.zip', 'instrument.json']"
    if b'navigator.serviceWorker.register' in work['script.js']:
        edit(work,'script.js',parts,parts[:-1]+", 'organ_return.py', 'form.js', 'source.js', 'source.css']")
    compile(work['bridge.py'],'bridge.py','exec')
    delta = {k:v for k,v in work.items() if v!=files.get(k)}
    files.update(delta)
    return sorted(delta)
