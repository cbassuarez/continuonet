"""Measure the same gesture against the actual unrequested performance."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json, sys, traceback

D = Path(__file__).resolve().parent
L = D.parents[1] / 'local/round060'
sys.path.insert(0, str(D.parent))
from round054.regression import capture as audit
panel = D.parent / 'round048/contact/panel.json'
assert audit.digest(panel.read_bytes()) == '16c4c012279bf204ed911965fc434f1b99c9b2545b812d9b81fc470351f4e8e7'
jobs = [row for row in audit.read(panel) if 'study' not in row['cfg']]
assert len(jobs) == 44
version = sys.argv[1]
assert version == '060'
spec = audit.read(D.parent / ('round' + version) / 'candidate.json')
audit.check(L.parent / ('round' + version) / spec['source'], version, spec['after_sha256'])
import reader, keyaudit, mr09, substitution15
from r024.strokes import strokes24
from r029 import join29
from r044 import back44
from r047 import bass47
from r048 import upper48
from r055 import guard55


def analyze(p):
    data = reader.verified59(p)
    ns, clock, ppq = dec = keyaudit.decode(data)
    assert keyaudit.scan(*dec)['passed'] and ppq == 960
    rows = p['fingering']['assignments']
    assert substitution15.verify(*dec, rows) and mr09.verify(p, dec) == p['mr09']['joined']
    assert ns == sorted((r['tick'], r['end'], r['pitch'], r['track']) for r in rows)
    doc = reader.performance(p)
    assert not doc['summary']['physical']['missing'] and not doc['summary']['physical']['unresolved_exact']
    assert doc['midi'] == sha256(data).hexdigest()
    assert ns == sorted((n['start'], n['stop'], n['pitch'], n['track']) for n in doc['contacts'])
    if 'strokes24' in p:
        assert strokes24.verify(p) == data
    return dict(midi=doc['midi'], hands=audit.finger(rows), tempo=audit.finger(clock),
                registration=audit.finger(p['registration']), contacts=audit.finger(doc['contacts']))


def check(row, mode, base, original):
    turn = mode == 'pince'
    kw = dict(pince={}) if turn else dict(stroke={'mode': mode})
    q = reader.chains(**row['cfg'], **kw)
    now = analyze(q)
    trace = q['round024']
    log = trace['pince' if turn else 'strokes24']
    success = log['status'] == 'explicit'
    assert log['status'] in ('explicit', 'declined', 'off')
    item = dict(status=log['status'], reference=log['reference'] == original['midi'],
                unchanged=original == now, midi=now['midi'])
    if not success or not item['reference']:
        return item
    assert now['midi'] != original['midi'] and now['tempo'] == original['tempo']
    assert now['registration'] == original['registration'] and base['bass'] == q['bass']
    assert not back44.lost(q, {m for m in back44.motions(base) if back44.physical(base, m)})
    assert base['round024'].get('performance54') == trace.get('performance54')
    guard55.support(base, q, None)
    r, s = [v['fingering']['assignments'] for v in (base, q)]
    if turn:
        bass47.witness(r, s, log)
    else:
        c = log['change']
        slot = base['structure'][c['slot']]
        a, b = c['cut'], round((slot['t'] + slot['d']) * 960)
        assert upper48.region(r, a, b)[0] == upper48.region(s, a, b)[0]
        if mode == 'alternate':
            notes, tempo, _ = keyaudit.decode(reader.verified59(q))
            tick = keyaudit.clock(tempo)
            hits = [(t, u, m) for t, u, m, h in notes if h == 2 and a <= t < b]
            keys = sorted(slot['voicing'])
            assert len(hits) == 9 and [m for t, u, m in hits] == keys + keys[::-1] + keys
            gaps = [(tick(hits[j][0]) - tick(max(u for t, u, m in hits[j-3:j]))) / 960000 for j in (3, 6)]
            assert min(gaps) >= 70
            steps=[[(tick(hits[j+k+1][0])-tick(hits[j+k][0]))/960000 for k in (0,1)] for j in (0,3,6)]
            assert min(min(x) for x in steps)>60 and len(set(map(tuple,steps)))>1
            item.update(lifts=gaps, steps=steps, slot=c['slot'])
            def save(p):
                n, t, ppq = keyaudit.decode(reader.verified59(p))
                return dict(notes=n, tempo=t, registration=p['registration'], midi=p['round024']['sha256'])
            (L / (version + '-' + row['id'] + '.json')).write_bytes(audit.jsonbytes(
                dict(anchor=a, stop=b, base=save(base), stroke=save(q))))
    return item


def main():
    cases, stats = [], Counter()
    sharded = len(sys.argv)>2
    if sharded:
        unit = int(sys.argv[2])
        assert 0 <= unit < 4
        global L
        L = L / spec['source'].replace('player','sweeps')
        L.mkdir(exist_ok=True)
    modes = ('off', 'alternate')
    for j, row in enumerate(jobs):
        if sharded and j%4!=unit:continue
        base = reader.chains(**row['cfg'])
        original = analyze(base)
        arms = {}
        for mode in modes:
            try:
                v = check(row, mode, base, original)
                stats['calls'] += 1
                stats['different_source'] += not v['reference']
                stats['changed_control'] += v['status'] != 'explicit' and not v['unchanged']
                stats[v['status']] += 1
                stats[mode] += v['status'] == 'explicit'
            except Exception:
                v = dict(error=traceback.format_exc())
                stats['errors'] += 1
                print(j, mode, v['error'][-330:], flush=True)
            arms[mode] = v
        cases.append(dict(id=row['id'], source=original, instrument=row['cfg']['instrument'],
                          automatic=bool(base.get('strokes24', {}).get('automatic52')), arms=arms))
        if j % 10 == 0:
            print(j, dict(stats), flush=True)
    print(dict(stats))
    out = dict(spec=spec, cases=cases, stats=stats, script=audit.digest(Path(__file__).read_bytes()))
    dest=L / (str(unit)+'.json') if sharded else D/'sweeps.json'
    dest.write_text(json.dumps(out, indent=1) + '\n')
    if version == '060':
        assert not stats['errors'] and not stats['changed_control'] and not stats['different_source']


if __name__ == '__main__':
    if sys.argv[-1]=='merge':
        data=[audit.read(L/spec['source'].replace('player','sweeps')/(str(i)+'.json')) for i in range(4)]
        assert all(x['spec']==spec and x['script']==audit.digest(Path(__file__).read_bytes())for x in data)
        cases=[data[i%4]['cases'][i//4] for i in range(len(jobs))]
        assert [a['id'] for a in cases]==[j['id'] for j in jobs]
        stats=Counter()
        for x in data:stats.update(x['stats'])
        print(stats)
        (D/'sweeps.json').write_text(json.dumps(dict(data[0],cases=cases,stats=stats),indent=1)+'\n')
    else:
        main()
