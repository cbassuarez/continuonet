"""Make complete ordinary and explicit versions before measuring the site sampler."""
from pathlib import Path
import csv, json, sys
D = Path(__file__).resolve().parent
L = D.parents[1] / 'local/round059'
sys.path.insert(0, str(D.parent))
from round024.takes import reading
from round054.regression import capture as audit

version = sys.argv[1]
assert version in ('058', '059')
spec = audit.read(D.parent / ('round' + version) / 'candidate.json')
player = L.parent / ('round' + version) / spec['source']
audit.check(player, version, spec['after_sha256'])
import reader, substitution15, keyaudit
from r029 import join29

source = D.parent / 'round048/contact'
earlier = {row['id']:row['public'][5] == '+' for row in csv.DictReader((source/'cases048.csv').read_text().splitlines())}
sample = next(row for row in audit.read(source/'panel.json') if row['cfg']['instrument'] == 'harpsichord'
              and 'study' not in row['cfg'] and earlier[row['id']])
assert sample['id'] == 'r047-round039-17'
cfg = audit.read(D.parent/'round057/transfer/panel.json')[0]['whole']
folder = L / ('takes-' + player.name)
folder.mkdir(exist_ok=True)
report = dict(checkpoint=spec['checkpoint'], cases={}, matched=[], memoryPairs=[], workerCount=0)
bank = dict(checkpoint=spec['checkpoint'], takes={})
trials = audit.read(D.parent / 'round054/trials/panel.json')
from round059.shake.extra import cases
extra=dict(cases())
for label, config in [('trill',extra['fresh-09']),('opening',extra['fresh-21']),
                      ('brush', sample['cfg']), ('ending', cfg),
                      ('circle', trials[8]['jobs']['single']), ('wave', trials[22]['jobs']['single'])]:
    pair, plans = [], []
    solo=label in ('trill','opening')
    for explicit in ((False,) if solo else (False, True)):
        name = ('return' if explicit else 'source') + '-r059-' + label
        cfg = dict(config, stroke={'mode':'alternate'}) if explicit else config
        p = reader.chains(**cfg)
        raw = reader.verified56(p)
        notes, tempo, ppq = dec = keyaudit.decode(raw)
        rows = p['fingering']['assignments']
        assert keyaudit.scan(*dec)['passed'] and ppq == 960 and substitution15.verify(*dec, rows)
        assert reader.performance(p)['midi'] == audit.digest(raw)
        join29.judge(p, {}, None, None)
        take = dict(reading(p), rounds=cfg['passes'])
        bank['takes'][name] = dict(config=cfg, take=take)
        report['workerCount'] += 1
        report['cases'][name] = dict(seed=p['seed'], instrument=p['instrument'], sha256=audit.digest(raw),
            events=len(p['bass']), seconds=take['length'], contacts=len(rows), archive=spec['checkpoint'],
            status=p['strokes24']['status'] if explicit else 'ordinary')
        (folder / (name + '.mid')).write_bytes(raw)
        pair.append(name)
        plans.append(p['round024'].get('performance54'))
        print(label, version, name, report['cases'][name], flush=True)
    if solo:
        event=4 if label=='trill' else 0
        report['memoryPairs'].append(dict(name=label, event=event, ids=pair, at=take['bass'][event]))
        continue
    q, r = [bank['takes'][k]['take'] for k in pair]
    if version == '059':
        assert q['bass'] == r['bass'] and plans[0] == plans[1]
        assert p['strokes24']['reference'] == report['cases'][pair[0]]['sha256']
        if label != 'ending':
            assert p['strokes24']['applied'] and len(q['notes']) + 6 == len(r['notes'])
            event = p['structure'][p['strokes24']['change']['slot']]['event']
            start, stop = q['bass'][event:event + 2]
            def outside(t):
                return [n for n in t['notes'] if not start <= n[1] < stop]
            assert outside(q) == outside(r)
            if label in ('wave', 'circle'):
                info = plans[0]
                assert not info['explicit'] and info['roll']['mode'] == label
                assert info['roll']['count'] == 3 and info['roll']['event'] == 0 and event >= 3
                assert info['ending']['mode'] == ('flourish' if label == 'wave' else 'spread')
                report['cases'][name]['automatic'] = info
        else:
            assert not p['strokes24']['applied'] and q == r
            event = len(p['bass']) - 1
        report['memoryPairs'].append(dict(name=label, event=event, ids=pair, at=q['bass'][event]))
        print(label, event, q['bass'][event])
(folder / 'source.json').write_bytes(audit.jsonbytes(bank))
(D / ('takes.json' if version == '059' else 'before.json')).write_text(json.dumps(report, indent=1) + '\n')
