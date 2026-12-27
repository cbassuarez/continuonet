"""Replay each delivered seed without retries and confirm the score adapter works."""
from pathlib import Path
import json, sys
version=sys.argv[1] if len(sys.argv)>1 else '078'
assert version.isdigit() and len(version)==3
D=Path(__file__).resolve().parent.parent/('round'+version)
L = D.parents[1] / 'local'
sys.path[:0] = [str(D.parent/'round054/accepted'), str(D.parent)]
from reference import fixtures, audit
from round054.regression import capture

read = capture.read
prior = read(D.parent / 'round056/accepted/results.json')
spec = read(D/'candidate.json')
previous = read(D.parent/'round071/accepted.json')
intermediate=read(D.parent/'round072/candidate.json')
assert prior['passed'] and prior['player']['archive'] == read(D.parent/'round058/accepted.json')['parent'] and previous['archive']==intermediate['parent']
assert read(D.parent/'round073/candidate.json')['parent']==intermediate['after_sha256']
assert spec['parent'] in [read(f)['after_sha256']for f in D.parent.glob('round[0-9][0-9][0-9]/candidate.json')if f.parent<D and f.parent.name>='round075']
cases, palette = fixtures()
capture.check(L/D.name/spec['source'], version, spec['after_sha256'])
import reader, keyaudit, substitution15
assert reader.chains is getattr(reader,'round'+version)
responses = []
contacts = 0
for i, (case, expected) in enumerate(cases):
    audit.trim()
    cfg = case['config']
    assert case['tries'] == 1 and cfg['seed'] == expected['seed']
    r = reader.chains(**cfg)
    raw = reader.verified59(r)
    doc = reader.performance(r)
    ns, tempo, ppq = dec = keyaudit.decode(raw)
    assert ppq == 960 and keyaudit.scan(*dec)['passed']
    assert ns == sorted((x['start'], x['stop'], x['pitch'], x['track']) for x in doc['contacts'])
    assert substitution15.verify(*dec, r['fingering']['assignments'])
    assert doc['midi'] == audit.hash_bytes(raw) and r['seed'] == expected['seed']
    responses.append(('requests' if i < 175 else 'repertoire', r['seed'], doc['midi'], audit.hash_bytes(audit.stable(doc))))
    contacts += len(ns)
    assert not doc['summary']['physical']['missing'] and not doc['summary']['physical']['unresolved_exact']
    if not i%25:print('read',i,flush=True)
assert len(responses) == 185
assert previous['native'] == len(responses)
print('native', contacts, flush=True)
script = {}
assert prior['adapter'] == audit.FILES['bridge'][1]
exec(compile(audit.source('bridge'), 'bridge.py', 'exec'), script)
assert script['reader'] is reader
messages = []
for _, _, cfg, expected in audit.bridge_cases(cases, palette):
    audit.trim()
    assert cfg['tries'] == 1
    ans = json.loads(script['realize'](json.dumps(cfg)))
    assert 'error' not in ans and ans['seed'] == expected['seed']
    messages.append(audit.digest(ans))
    if not len(messages)%25:print('site',len(messages),flush=True)
invalid = dict(palette[0]['config'], text='C3*1 G2:22*2 C3:53*1')
assert json.loads(script['realize'](json.dumps(invalid))) == prior['bridge']['invalid']
assert len(messages) == 220
report = dict(archive=spec['after_sha256'], parent=spec['parent'], native=len(responses), contacts=contacts,
              ledgers=audit.digest(responses), bridge=len(messages), responses=audit.digest(messages),
              invalid=prior['bridge']['invalid'])
print(report)
(D/'accepted.json').write_text(json.dumps(report, indent=1) + '\n')
