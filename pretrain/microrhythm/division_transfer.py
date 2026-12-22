"""Descriptive MR10 transfer from a frozen clock to aligned Couperin recordings."""
from collections import Counter
from hashlib import sha256
import json
import math
from statistics import median

from division_fit import OUT, SRC, compare, save
from division_clock import shape
import division_scan as scan

CLOCK = OUT/'clock.json'
FRENCH = OUT/'french/rows.jsonl'
SHA = 'd5bcacd1f2946fb7f980145ddcd706f75e5c84603f6ee55bd59da2e871795dcb'
FIELDS = ('even','old','position','path','shuffled')
SLICES = ('pace','line','detector','playable')


def detector_candidates(sources):
    """Reapply pre-overlap acoustic gates to the original mixtures, within used cuts."""
    result = set()
    for name,src in sources.items():
        file = scan.WORK/f'v14/corpus14/peaks/{name}.json'
        assert scan.digest(file) == src['peaks']
        audio = scan.load(file)
        assert audio['sha256'] == src['audio']
        for piece,(a,b) in src['bounds'].items():
            assert not piece.startswith('08_')
            raw = [e for e in audio['events'] if a <= e[0] < b]
            events = list(scan.line(list(scan.peaks(raw))))
            for j in range(len(events)):
                for r in scan.candidates(events,j):
                    result.add((name,r['time'],tuple(r['pitches']),tuple(r['gaps'])))
    return result


def classify(model,r,offset,detected):
    """Separate pace, path and actual detection. Never modify or subdivide a window."""
    gaps = r['gaps']
    ps = [p+offset for p in r['pitches']]
    n = len(gaps)
    assert 3 <= n == len(ps)-1
    r['pace'] = 4 <= n <= 10 and .05 <= min(gaps) and max(gaps) <= .30 and median(gaps) <= .185
    # Treat target pitches alone as clear. Retain the scan's geometry and median strength.
    path = [(t,p,w,p>=55,True) for t,p,w in zip(r['on'],ps,r['strength'],strict=True)]
    r['line'] = any(c['gaps']==gaps and c['pitches']==ps for c in scan.candidates(path,0))
    r['detector'] = (r['track'],r['on'][0],tuple(ps),tuple(gaps)) in detected
    try:
        shape(model,r['pitches'],sum(gaps))
        r['playable'] = True
    except ValueError:
        r['playable'] = False
    assert not r['line'] or (r['pace'] and r['playable'])
    assert not r['detector'] or r['line']


def summary(model,part):
    return dict(windows=len(part), gaps=sum(len(r['gaps']) for r in part),
                locations=len({(r['piece'],r['voice'],r['score_on']) for r in part}),
                rmse=compare(model,part) if part else None)


def group(model,part,players):
    result = summary(model,part)
    by = result['players'] = {who:summary(model,[r for r in part if r['player']==who])
                              for who in players}
    if part:
        for key in FIELDS:
            means = [p['rmse'][key]**2 for p in by.values() if p['windows']]
            assert math.isclose(result['rmse'][key],math.sqrt(sum(means)/len(means)),rel_tol=1e-10)
    return result


def main():
    assert scan.digest(CLOCK) == SHA == scan.load(OUT/'fit.json')['model_sha256']
    model = scan.load(CLOCK)
    assert model['input_sha256'] == scan.digest(SRC)
    sources = scan.load(OUT/'french/audit.json')['sources']
    ledger = scan.load(OUT/'runs/ledger.json')
    for track in sources:
        assert ledger[track]['split']=='external' and ledger[track]['rows']==0
        assert {e['split'] for e in ledger.values() if e['player']==ledger[track]['player']}=={'external'}
    detected = detector_candidates(sources)
    rows = [json.loads(s) for s in FRENCH.read_text().splitlines()]
    skipped = Counter(r['value'] for r in rows if r['quarter'] not in (.125,.25))
    rows = [r for r in rows if r['quarter'] in (.125,.25)]
    players = sorted({r['player'] for r in rows})
    for r in rows:
        classify(model,r,sources[r['track']]['offset'],detected)
    report = dict(model_sha256=SHA,data_sha256=scan.digest(FRENCH),
                  mean=model['mean'],variation=model['variation'],excluded=skipped,
                  windows=[dict(**{k:r[k] for k in ('player','piece','voice','score_on','value',*SLICES)},
                                on=r['on'][0],rmse=compare(model,[r])) for r in rows])
    results = report['groups'] = {}
    lines = []
    for name,w in [('all',None),('16th',.25),('32nd',.125)]:
        part = [r for r in rows if w is None or r['quarter']==w]
        groups = results[name] = dict(full=group(model,part,players))
        for key in SLICES:
            groups[key] = {side:group(model,[r for r in part if r[key]==flag],players)
                           for side,flag in [('in',True),('out',False)]}
        for label,g in [('All',groups['full']),*groups['full']['players'].items(),
                        *[(s+' '+side,groups[s][side]) for s in SLICES for side in ['in','out']]]:
            if g['windows']:
                line = [name,label,str(g['windows']),str(g['gaps'])]+[f"{g['rmse'][k]:.5f}" for k in FIELDS]
                lines.append('| '+' | '.join(line)+' |')
    assert scan.digest(CLOCK) == SHA
    save(OUT/'transfer.json',report)
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
