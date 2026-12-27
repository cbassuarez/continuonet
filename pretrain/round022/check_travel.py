"""Use exactly the frozen ordinary panel and record every failed attempt."""
from collections import Counter
from panel import OUT, TRIAL, job, load
from travel import centre, observation, try_arm
import json


def run():
    respond = load(TRIAL)
    counts = Counter()
    with (OUT / 'travel.jsonl').open('w') as out:
        for seed in range(1, 65):
            cfg = job(seed)
            row = dict(seed=seed)
            try:
                base = respond(cfg)
                direction = 1 if centre(base['structure'][3]['voicing']) < 67 else -1
                row.update(near=observation(base, 4), sha=base['mr06']['sha256'], direction=direction)
                for arm in ('shift', 'thin', 'breath'):
                    try:
                        p, observed = try_arm(cfg, respond, base, 4, direction, arm)
                        row[arm] = dict(observed, sha=p['mr06']['sha256'])
                        counts[(arm, observed['choice'])] += 1
                    except (ValueError, AssertionError, RuntimeError) as e:
                        row[arm] = dict(error=str(e)[:600])
                        counts[(arm, str(e)[:32])] += 1
            except (ValueError, AssertionError, RuntimeError) as e:
                row['error'] = str(e)[:600]
            print(json.dumps(row,default=lambda x:x.tolist()), file=out, flush=True)
    print(counts)


if __name__ == '__main__':
    run()
