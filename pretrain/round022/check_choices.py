"""Replay the predeclared movement panel, retaining all unavailability and sampled choices."""
from collections import Counter
import json
from panel import job, load, OUT
from build import HERE, package


def main():
    source = [json.loads(line) for line in (OUT/'travel.jsonl').read_text().splitlines()]
    assert [r['seed'] for r in source] == list(range(1,65))
    player = package()
    respond = load(player)
    from r022.runtime import handle

    records = []
    for row in source:
        seed = row['seed']
        results = {'seed':seed}
        for mode in ('choose','cross'):
            packet = job(seed)
            packet['config']['round022'] = {'mode':mode, 'event':4}
            try:
                tr = handle(packet,respond)['round022']
            except ValueError as exc:
                if 'error' not in row or 'No verified MR06 reading' not in str(exc):
                    raise
                results['error'] = 'no verified reference'
                break
            d = tr['details']
            assert d['reference'] == row['sha']
            for arm, attempt in d['attempts'].items():
                assert attempt.get('sha256') == row[arm].get('sha')
            selected = d['selected']
            assert tr['sha256'] == (row['sha'] if selected in ('near','reference') else row[selected]['sha'])
            assert tr['verified']['bass'] and not tr['verified']['misses']
            offered = d.get('conditional',{})
            choice = d.get('actual',{}).get('choice','declined')
            assert (not offered and choice == 'declined') or (choice in offered and abs(sum(offered.values())-1)<1e-8)
            results[mode] = dict(arm=selected, choice=choice, changed=tr['changed'], offered=offered,
                                 probabilities=d['probabilities'], sha256=tr['sha256'])
        records.append(results)
        if seed % 8 == 0:
            print(seed,flush=True)

    report = {'model':player.name,'requests':len(records),'reference_declines':[r['seed'] for r in records if 'error' in r]}
    for mode in ('choose','cross'):
        valid = [r[mode] for r in records if mode in r]
        multi = [d for d in valid if len(d['offered']) > 1]
        report[mode] = dict(verified=len(valid), changed=sum(d['changed'] for d in valid),
                            outcomes=Counter(d['choice'] for d in valid),
                            competing=Counter(d['choice'] for d in multi),
                            changed_seeds=[r['seed'] for r in records if r.get(mode,{}).get('changed')])
    (OUT/'choices.json').write_text(json.dumps(records,indent=2)+'\n')
    (HERE/'choices.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report)


if __name__ == '__main__':
    main()
