"""Re-read the matched banks and export a compact replay manifest."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from perform_study import HERE, ROOT
from study_bank import ARMS, cases


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def report(runs):
    entries = ['player/checkpoint.json','local/pretrain/round-014/player/mr06/perform.py']
    entries += ['pretrain/specials/'+s for s in (
        'PLAN.md','examples.json','study_bank.py','perform_study.py','tonus.py','steps.py','fifths.py',
        'thirds.py','bass_turn.py','steps.json','fifths.json','thirds.json','returns.json',
        'left/weights.json','left/clock.json','left/ensemble.json','left/policy.py')]
    result = dict(inputs={f:digest(ROOT/f) for f in entries},
                  initial={s:digest(runs/('initial-'+s+'.py')) for s in ('perform','tonus')})
    result['projection_tonus'] = digest(runs/'projection-tonus.py')
    for label, first, middle, last in [('standalone','standalone','checked','roles'),
                                       ('mr06','mr06','checked-mr06','roles-mr06')]:
        old = read(runs/first/'summary.json')
        before = read(runs/first/'outcomes.json')
        projection = read(runs/middle/'outcomes.json')
        after = read(runs/last/'outcomes.json')
        bank = read(runs/last/'bank.json')
        assert bank==read(runs/first/'bank.json')==dict(cases())
        summary = read(runs/last/'summary.json')
        for name, rows in after.items():
            assert rows['base']==before[name]['base']
            for arm in ('base','keyboard','clock'):
                assert rows[arm]==projection[name][arm]
            for arm, row in rows.items():
                if row['passed']:
                    assert row['midi']==digest(runs/last/name/(arm+'.mid'))
        roles = Counter((r['route']+' '+r['degree']) for study in after.values()
                        for r in study['steps'].get('choices',[]))
        assert not summary['steps']['lost'] and not summary['keyboard']['lost']
        result[label] = dict(
            cases=len(bank), bank_sha256=digest(runs/last/'bank.json'),
            initial_passed={arm:old[arm]['passed'] for arm in ARMS},
            after_projection=read(runs/middle/'summary.json')['steps']['passed'],
            reclassified=[n for n in after if projection[n]['steps'].get('choices')
                          != after[n]['steps'].get('choices')],
            initial_losses=old['steps']['lost'], passes={arm:summary[arm]['passed'] for arm in ARMS},
            changed_from_base={arm:len(summary[arm]['changed']) for arm in ARMS},
            failed=summary['steps']['failures'], added=summary['steps']['gained'],
            lost=summary['steps']['lost'], roles=roles,
            changes_vs_rules=summary['steps']['different_from_rules'],
            changes_vs_interval=summary['steps']['different_from_interval'],
            keyboard_changes_vs_clock=summary['keyboard']['different_from_clock'],
            examples={n:{arm:row['midi'] for arm,row in after[n].items() if row['passed']}
                      for n in ['312','gcf-major','gcf-minor','return-813','short-turn','plain']},
            all_midi={arm:sha256(json.dumps([r[arm].get('midi') for r in after.values()]).encode()).hexdigest()
                      for arm in ARMS})
    return result


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--runs',type=Path,default=ROOT/'local/specials/runs')
    parser.add_argument('--out',type=Path,required=True)
    args = parser.parse_args()
    args.out.write_text(json.dumps(report(args.runs),indent=2)+'\n')
