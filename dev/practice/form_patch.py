"""Install sectional playback on a pickup-aware reader with R106 history."""
from pathlib import Path

HERE = Path(__file__).resolve().parent


def install(files, edit):
    files['form.js'] = (HERE / 'form.js').read_bytes()
    files['organ_return.py'] = (HERE / 'organ_return.py').read_bytes()
    marker = "py.FS.writeFile('/player/bridge.py', await (await bridge).text());"
    edit(files, 'worker.js', marker, marker+"""
  const organ = await fetch(new URL('./organ_return.py', import.meta.url));
  if (!organ.ok) throw new Error('Cannot load organ registration');
  py.FS.writeFile('/player/organ_return.py', await organ.text());""")
    for name in ('script.js', 'plain/script.js'):
        if name.startswith('plain/') and name not in files:
            continue
        edit(files, name, "import { PRESETS } from './presets.js';",
             "import { PRESETS } from './presets.js';\nimport { formOf, atStrain } from './form.js';")
        edit(files, name, 'if (light.length) config.light = light;',
             'if (light.length) config.light = light;\n  const form = formOf(of);\n  if (form) config.form = form;')
        edit(files, name, 'function playing() {', '''function playing() {
  const where = atStrain(whole, sounding);
  if (where && piece.passes === 1) return where;''')
        edit(files, name, ": first ? 'The upper staff shows", ": first && !whole?.form ? 'The upper staff shows")

    # Retain the same adapter, including its silence, bare bass and projection checks.
    edit(files, 'bridge.py', 'def realize(config):\n    c = json.loads(config)',
         'def _read(c, section=False):')
    edit(files, 'bridge.py', "seed=c['seed'], length=length, bass=bass, notes=notes,",
         """seed=c['seed'], length=length, bass=bass, notes=notes,
        **({'variation': p['round024']['variation106']} if section else {}),""")
    # In a strain, both preview notes have their own indices. The original
    # adapter otherwise treats a finish as a single optional closing note.
    edit(files, 'bridge.py', '    def schedule(p):', """    written_count = count
    def schedule(p):
        count = len(p['bass']) if section else written_count""")
    for flag in ('hands', 'silent'):
        edit(files, 'bridge.py', f"{flag}, count, bool(c.get('finish'))",
             f"{flag}, count, not section and bool(c.get('finish'))")
    files['bridge.py'] += b'\n\n' + (HERE / 'form_bridge.py').read_bytes()
    compile(files['bridge.py'], 'bridge.py', 'exec')

    # A composite has one MIDI digest per reader call and one scheduled-event digest.
    if 'checkpoint.js' not in files:
        return
    edit(files, 'checkpoint.js', 'segments.push({ seed, midiSHA256: sha256, input,',
         'segments.push({ seed, [reading.trace?.sections ? "scheduleSHA256" : "midiSHA256"]: sha256, input,')
    edit(files, 'checkpoint.js', ' · MIDI ${sha256.slice(0, 12)}',
         " · ${reading.trace?.sections ? 'Schedule' : 'MIDI'} ${sha256.slice(0, 12)}")
