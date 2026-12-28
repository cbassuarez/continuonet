"""Optional in-memory study for the pickup-aware, last-resort practice bridge."""
from pathlib import Path


def install(files,edit):
    # This is local to a complete ABACA. No persistent continuation schema change.
    edit(files,'bridge.py',"    previous = c.pop('continuation', {}) or {}",
         "    configured = dict(c)\n"
         "    previous = c.pop('continuation', {}) or {}")
    call='    phase, sections = _pickup_sections(c, path, words)'
    edit(files,'bridge.py',call,call+'\n    pickup_memory = _Reprise(configured,plan,phase)')
    edit(files,'bridge.py','        r = _with_resolution(part)',
         '        r = pickup_memory.read(part,j,_with_resolution)')
    edit(files,'bridge.py','        issued = len(notes)',
         "        if pickup_memory.report.get('restated'):\n"
         "            trace[-1]['reprise'] = pickup_memory.report\n"
         "        issued = len(notes)")
    files['bridge.py'] += b'\n' + Path(__file__).with_name('reprise.py').read_bytes()
    compile(files['bridge.py'],'bridge.py','exec')
