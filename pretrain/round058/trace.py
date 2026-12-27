"""Inspect the R056 cases whose performance trace disappeared on an explicit call."""
from pathlib import Path
import sys, json
D = Path(__file__).resolve().parent
sys.path.insert(0, str(D))
assert sys.argv[1:] == ['056']
import panel as study
from r047 import bass47
from r048 import upper48
from r055 import guard55
from r044 import back44

old = study.audit.read(D / 'panel-056.json')
new = study.audit.read(D / 'panel-058.json')
records = []
for a, b, job in zip(old['cases'], new['cases'], study.jobs, strict=True):
    assert a['id'] == b['id'] == job['id'] and a['source'] == b['source']
    failed = [k for k, v in a['arms'].items() if 'error' in v]
    if not failed:
        continue
    p = study.reader.chains(**job['cfg'])
    assert study.analyze(p) == a['source']
    for mode in failed:
        assert "assert base['round024'].get('performance54')" in a['arms'][mode]['error']
        assert mode != 'pince'
        q = study.reader.chains(**job['cfg'], stroke={'mode': mode})
        info = study.analyze(q)
        assert info['registration'] == a['source']['registration'] and info['tempo'] == a['source']['tempo']
        assert p['bass'] == q['bass'] and not back44.lost(q, {m for m in back44.motions(p) if back44.physical(p, m)})
        guard55.support(p, q, None)
        log = q['strokes24']
        assert log['status'] == 'explicit' and log['reference'] == a['source']['midi']
        c = log['change']
        s = p['structure'][c['slot']]
        t, u = c['cut'], round(960*(s['t'] + s['d']))
        assert upper48.region(p['fingering']['assignments'], t, u)[0] == upper48.region(q['fingering']['assignments'], t, u)[0]
        assert b['arms'][mode]['status'] == 'explicit'
        records.append(dict(id=a['id'], mode=mode, old=p['round024'].get('performance54'),
            explicit=q['round024'].get('performance54'), midi=info['midi'], identical=info['midi']==b['arms'][mode]['midi']))
assert len(records) == 9
print([(r['id'], r['mode'], r['old']['status'], r['identical']) for r in records])
(D / 'trace.json').write_text(json.dumps(records, indent=1) + '\n')
