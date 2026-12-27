"""Verify the assembled checkpoint in isolation, including a separate native parent."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

from build import HERE, PARENT, STORE, fingerprint, hashes, package
from panel import job

RUN = """
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
import reader
assert Path(reader.__file__).resolve().parent == Path.cwd()
out = []
for label, cfg, study in json.load(sys.stdin):
    try:
        if study is None:
            p = reader.continuo(**cfg, placement='free')
            reader.verified06(p)
            out.append(p['mr06']['sha256'])
            continue
        p = reader.round022(**cfg, study=study)
        reader.verified22(p)
        tr = p['round022']
        assert tr['verified']['bass'] and not tr['verified']['misses']
        assert tr['mode'] == study['mode'] and len(tr['meter']) == len(p['bass'])
        assert tr['meter'][-1]['boundary_after'] == 'stop'
        if label == 'major':
            p['actions'][0]['m'] += 1
            try:
                reader.verified22(p)
            except ValueError as exc:
                assert 'changed after' in str(exc)
            else:
                raise AssertionError('Changed MIDI was accepted')
        out.append(tr)
    except reader.NoReading:
        out.append(None)
if study is not None:
    try:
        reader.round022(**cfg, study={'mode':'cross', 'event':False})
    except RuntimeError as exc:
        assert 'Mark a new clause' in str(exc)
    else:
        raise AssertionError('Bad join was accepted')
json.dump(out, sys.stdout)
"""


def run(directory, cases):
    proc = subprocess.run([sys.executable, '-IB', '-c', RUN], cwd=directory, check=True,
                          text=True, input=json.dumps(cases), stdout=subprocess.PIPE)
    return json.loads(proc.stdout)


def verify(directory):
    cases = []
    def add(label, cfg, *modes):
        for mode in modes:
            cases.append((label, cfg, dict(mode=mode, event=4)))

    for label, third in [('major','85n3'),('minor','853')]:
        cfg = job(71102, ('Cm','C3*2 F2:6*2 | Ab2:763*2 G2:' + third + '*2'))['config']
        add(label, dict(cfg, bpm=76), 'reference', 'cadence', 'duration', 'plain')
    roll = job(71104, ('C','C3*4 | F3*4 | G3*4 | C3*4'))['config']
    add('roll', dict(roll, bpm=78, timing='auto'), 'reference','up','down','rasgueado')
    add('join6', job(6)['config'], 'near','shift','thin','breath','choose','cross')
    add('join1', job(1)['config'], 'shift','breath','choose','cross')
    add('fresh', job(220901, ('G','G2*4 | C3*4 | D3*4 | G2*4'))['config'], 'reference','cadence')
    add('return', job(220902, ('Em','E3*4 | C3*4 | B2:5#3*4 | E3*4'), 3)['config'], 'reference','cadence')

    prompts = {k:c for k,c,_ in cases}
    parent = dict(zip(prompts, run(PARENT, [(k,c,None) for k,c in prompts.items()]), strict=True))
    traces = run(directory, cases)
    rows = {}
    for (label, cfg, study), trace in zip(cases, traces, strict=True):
        mode = study['mode']
        if parent[label] is None:
            assert label in ('fresh','return') and trace is None
            rows[label] = dict(declined=True)
            continue
        digest = trace['sha256']
        d = trace['details']
        assert d['reference'] == parent[label] and trace['changed'] == (digest != parent[label])
        if mode in ('near','reference') or label in ('fresh','return'):
            assert not trace['changed']
        if mode in ('up','down','rasgueado','shift','thin','breath','cross'):
            assert trace['changed']
        if mode == 'cadence' and label in ('major','minor'):
            a, = d['approaches']
            assert trace['changed'] and a['degree'] == ('V' if label == 'major' else 'v')
            assert [r['finish'] for r in a['lines']] == [71 if label == 'major' else 70,74,79]
            assert [r['start'] for r in a['lines'] if r['interior']] == [77]
            assert a['lines'][-1]['fixed'] and not a['faults']
        if mode in ('choose','cross'):
            assert d['selected'] == 'near' or d['attempts'][d['selected']]['sha256'] == digest
            assert ('near' in d['conditional']) == (mode == 'choose')
            assert abs(1-sum(d['conditional'].values())) < 1e-10
        if label == 'return':
            assert [r['i'] for r in trace['meter'] if r['boundary_after']=='turnaround'] == [3,7]
        row = dict(sha256=digest, changed=trace['changed'])
        if 'actual' in d:
            row.update(selected=d['selected'], choice=d['actual']['choice'],
                       keys=d['actual']['after'], gap_ms=d['actual']['gap_ms'])
            if 'conditional' in d:
                row['available'] = list(d['conditional'])
        rows.setdefault(label,{})[mode] = row
    assert len({x['sha256'] for x in rows['roll'].values()}) == 4
    assert len(rows['join6']['thin']['keys']) == 2 < len(rows['join6']['shift']['keys'])
    assert rows['join1']['shift']['gap_ms'] < 45 <= rows['join1']['breath']['gap_ms'] <= 85
    return rows


def panel():
    data = list(map(json.loads, (STORE/'travel.jsonl').read_text().splitlines()))
    assert [r['seed'] for r in data] == list(range(1,65))
    counts = {}
    for arm in ['near','shift','thin','breath']:
        valid = [r for r in data if 'choice' in r.get(arm,{})]
        counts[arm] = dict(accepted=len(valid), observed=dict(Counter(r[arm]['choice'] for r in valid)))
        if arm in ('thin','breath'):
            paired = [r for r in valid if 'sha' in r['shift']]
            counts[arm].update(with_shift=len(paired), different=sum(r[arm]['sha'] != r['shift']['sha']
                                                                          for r in paired))
    return counts


def main():
    archive = package().with_suffix('.zip')
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        with zipfile.ZipFile(archive) as z:
            z.extractall(folder)
            actual = hashes(folder)
            assert len(actual) == len(z.namelist())
        manifest = json.loads((folder/'r022/manifest.json').read_bytes())
        del actual['r022/manifest.json']
        assert actual == manifest['files'] and fingerprint(actual) == manifest['sha256']
        data = dict(model=manifest['sha256'], parent=manifest['parent'], files=len(actual)+1,
                    archive=sha256(archive.read_bytes()).hexdigest(), panel=panel(), takes=verify(folder))
    path = HERE/'integration.json'
    path.write_text(json.dumps(data, indent=2)+'\n')
    print(path, data['model'], data['panel'])


if __name__ == '__main__':
    main()
