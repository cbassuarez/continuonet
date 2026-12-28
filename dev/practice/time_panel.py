"""Paired, native R120 timing diagnostic. No audio, server, fitted model or reader edits.

OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 .venv/bin/python -IB dev/practice/time_panel.py
"""
from collections import Counter
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
from statistics import mean, median
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import passage_audit as pa

PIN = '4f134d4cd3f6c2ba8512222fc977adf8a3b8279a822d211ca3a5f7bea99529c2'
OUT = ROOT/'local/instrument_practice/time_panel.json'
SEEDS = (71111, 71128, 42017, 19261)
BASE = dict(key='C', passes=1, tries=4, instrument='harpsichord', timing='micro',
            closing='italian', school='diruta', florid=1, silent=[])
HOST = 3


def cells():
    # Keep the first three events, the next two obligations, the closing
    # bars and score length fixed. Pay back the time three attacks later.
    for q, bpm in ((.5, 60), (.5, 30), (1, 60), (2, 120),
                   (1, 30), (2, 60), (4, 120), (2, 30), (4, 60),
                   (8, 120), (4, 30), (8, 60)):
        text = ('C3*4 | G2:6*2 A2*2 | '
                f'F3:53*{q:g} D3:6*4 G2:7*2 C3*{10-q:g} | A2*4 | G2:4-3*4 | C3*4')
        key = f'air4-q{q:g}-{bpm}'
        args = dict(BASE, meter=4, style='air', bpm=bpm, text=text)
        yield key, q, args
        if (q, bpm) == (4, 60):
            yield 'zero', q, dict(args, florid=0)
    # Three written quarters in both meters. Only the signature and genre
    # vary across rows at each tempo. The 6/8 style contrast is idiomatic.
    triple = ('C3*3 | G2:6*1.5 A2*1.5 | F3:53*3 | D3:6*3 | '
              'G2:7*1.5 C3*1.5 | A2*3 | G2:4-3*3 | C3*3')
    for bpm in (60, 120):
        for label, sig, style in (('simple', 3, 'air'), ('compound', '6/8', 'air'),
                                  ('sicilienne', '6/8', 'sicilienne'), ('gigue', '6/8', 'gigue')):
            yield f'{label}-{bpm}', 3, dict(BASE, meter=sig, style=style, bpm=bpm, text=triple)


def observe(api, config, q, seed):
    try:
        take = pa.capture(api, dict(config, seed=seed))
    except ValueError as error:
        return dict(seed=seed, refusal=str(error)[:240])
    actual = take['score'][HOST]
    assert actual[:3] == [53, 8 if config['meter'] == 4 else 6, q]
    start, stop = take['bass'][HOST:HOST+2]
    measures = pa.measure(take['contacts'], start, stop)
    keys = [c for c in take['contacts'] if c['hand']=='R' and start <= c['on'] < stop]
    assert len(keys) == measures['attacks']
    seconds = stop-start
    assert seconds > 0
    # One independent performed microseconds-per-quarter value covers the host.
    mpq = round(1e6*seconds/q)
    assert abs(seconds - q*mpq/1e6) < 1e-8
    right = sorted({x['tick'] for x in keys})
    gaps = [b-a for a, b in zip(right, right[1:])]
    return dict(seed=seed, played=take['played'], sha256=take['sha256'], mpq=mpq,
                verified=take['verified'], figures=take['figures'], seconds=round(seconds, 7),
                rate=len(keys)/seconds, attacks=measures['attacks'], onsets=measures['groups'],
                singles=measures['singles'], runs=len(measures['stepRuns']),
                run_notes=measures['stepNotes'], longest=measures['longestStepRun'],
                connected=measures['longestConnected'], no_key=measures['noRightKeySeconds'],
                early=sum(x['on']-start < .06 for x in keys),
                distinct=measures['distinctPitches'], gap_ticks=median(gaps) if gaps else None,
                left=sum(x['hand']=='L' and start <= x['on'] < stop for x in take['contacts']),
                kinds=dict(Counter(x['kind'] for x in keys)))


def summary(rows):
    good = [r for r in rows if 'played' in r]
    if not good:
        return dict(verified=0)
    def values(k):
        return [r[k] for r in good]
    return dict(verified=len(good), retries=sum(r['seed']!=r['played'] for r in good),
                attacks=values('attacks'), runs=values('runs'), actual_seconds=values('seconds'),
                any_run=sum(z>0 for z in values('runs')),
                means={k: round(mean(values(k)), 5) for k in
                       ('seconds', 'attacks', 'onsets', 'rate', 'runs', 'run_notes', 'longest',
                        'connected', 'early', 'distinct', 'no_key', 'left')})


def contrasts():
    fixed = {1: ((.5, 30), (1, 60), (2, 120)),
             2: ((1, 30), (2, 60), (4, 120)),
             4: ((2, 30), (4, 60), (8, 120)), 8: ((4, 30), (8, 60))}
    for seconds, levels in fixed.items():
        for (a, slow), (b, fast) in combinations(levels, 2):
            yield 'fixed_seconds', f'air4-q{a:g}-{slow}', f'air4-q{b:g}-{fast}'
    for q, fast, slow in ((.5, 60, 30), (1, 60, 30), (2, 120, 60), (2, 60, 30),
                          (4, 120, 60), (4, 60, 30), (8, 120, 60)):
        yield 'fixed_value', f'air4-q{q:g}-{fast}', f'air4-q{q:g}-{slow}'
    for bpm in (60, 120):
        yield 'meter', f'simple-{bpm}', f'compound-{bpm}'
        yield 'style', f'sicilienne-{bpm}', f'gigue-{bpm}'
        yield 'style', f'compound-{bpm}', f'sicilienne-{bpm}'
    for name in ('simple', 'compound', 'sicilienne', 'gigue'):
        yield 'fixed_value', name+'-120', name+'-60'
    yield 'amount', 'zero', 'air4-q4-60'


def pair(cells, kind, a, b):
    if kind=='fixed_seconds':
        assert cells[a]['planned']==cells[b]['planned']
    data = []
    for r, s in zip(cells[a]['rows'], cells[b]['rows'], strict=True):
        assert r['seed']==s['seed']
        if r.get('played')!=r['seed'] or s.get('played')!=s['seed']:
            continue
        ratio = s['seconds']/r['seconds']
        data.append(dict(seed=r['seed'], duration_ratio=ratio,
                         within_2pct=max(1/ratio, ratio)<=1.02,
                         **{k:s[k]-r[k] for k in ('attacks','runs','run_notes','onsets','rate')}))
    def profile(group):
        return {k:dict(greater=sum(r[k]>0 for r in group), tied=sum(r[k]==0 for r in group),
                       fewer=sum(r[k]<0 for r in group), mean=round(mean(r[k] for r in group), 6))
                for k in ('attacks', 'runs', 'run_notes')} if group else {}
    return dict(kind=kind, first=a, second=b, pairs=data, difference=profile(data),
                matched_clock=profile([r for r in data if r['within_2pct']]))


def match_clock(api, table):
    """Exploratory second pass. Change the longer value's BPM only.

    Select by clock discrepancy alone. Never mask a refusal or a seed
    retry, or choose a performance by the amount of right-hand movement.
    """
    for q, slow in ((1,60),(2,60),(4,60),(4,30)):
        first, second = f'air4-q{q}-{slow}', f'air4-q{2*q}-{slow*2}'
        x, y = table[first], table[second]
        for a, b in zip(x['rows'], y['rows'], strict=True):
            if a.get('played') != a['seed'] or b.get('played') != b['seed']:
                continue
            target = a['seconds']
            trial = dict(b, bpm=y['config']['bpm'])
            attempts = [trial]
            def error(z):
                return max(z['seconds']/target, target/z['seconds']) - 1
            for _ in range(3):
                if error(trial) <= .02:
                    break
                bpm = max(30,min(200,round(trial['bpm']*trial['seconds']/target)))
                if any(r['bpm']==bpm for r in attempts):
                    break
                trial = dict(observe(api, dict(y['config'], bpm=bpm), 2*q, b['seed']), bpm=bpm)
                attempts.append(trial)
                if trial.get('played') != b['seed']:
                    break
            keep = min((r for r in attempts if r.get('played')==b['seed']),key=error)
            print('same clock', first, second, b['seed'], keep['bpm'], round(error(keep),4),
                  a['attacks'],keep['attacks'],a['runs'],keep['runs'],flush=True)
            yield dict(first=first,second=second,seed=b['seed'],target=target,attempts=attempts,
                       nearest=keep['bpm'],error=error(keep),matched=error(keep)<=.02,
                       attack_delta=keep['attacks']-a['attacks'],run_delta=keep['runs']-a['runs'])


def main():
    assert sys.dont_write_bytecode and __debug__
    if sys.argv[1:] not in ([], ['--speaking']):
        raise SystemExit('Use --speaking to test the mounted practice trial')
    study = bool(sys.argv[1:])
    api, meta = pa.load(None if study else 120)
    if study:
        assert '_speak_read' in api, 'Set CONTINUONET_ROUND=120 CONTINUONET_SPEAK=1'
    assert meta['checkpoint']==PIN and '_audit_policy' not in api
    print(meta, flush=True)
    table = {}
    for label, q, cfg in cells():
        rows = [observe(api, cfg, q, seed) for seed in SEEDS]
        table[label] = dict(config=cfg, quarters=q, planned=q*60/cfg['bpm'],
                            rows=rows, summary=summary(rows))
        print(label, [(r['attacks'],r['runs'],round(r['seconds'],3)) if 'played' in r
                      else r['refusal'] for r in rows], flush=True)
    pairs = [pair(table,*args) for args in contrasts()]
    tuned = list(match_clock(api,table))
    sources = {str(path.relative_to(ROOT)):sha256(path.read_bytes()).hexdigest() for path in
               (Path(__file__).resolve(), Path(pa.__file__), ROOT/'pretrain/round120/candidate.json',
                Path.cwd()/'r120/open120.py', Path.cwd()/'record.py')}
    if study:
        path=pa.STUDY/'speaking.py'
        sources[str(path.relative_to(ROOT))]=sha256(path.read_bytes()).hexdigest()
    result = dict(**meta, sources=sources, seeds=SEEDS, host_index=HOST, cells=table,
                  contrasts=pairs, matched=tuned, definition=pa.measure.__doc__, notes=[
                      'Clock is measured between the target and the next committed bass attack.',
                      'Equal requested seconds can differ after expressive timing. Paired counts exclude retries.',
                      'Exploratory matched rows adjust the longer value up to three times by observed duration ratio. Read only pairs matched within 2%.',
                      'The 4/4 exercise compensates length on the third event after the target.',
                      'Changing the BPM retimes the whole phrase. Neither harmony nor fingering is frozen.',
                      'Runs stop at the target boundaries and need four single attacks. They are a proxy.',
                      'Only four seeds per condition. This tests native behavior, not historical frequency.'])
    raw = json.dumps(result, ensure_ascii=False, indent=1)+'\n'
    dest = OUT.with_name('time_panel_'+meta['session'][:12]+'.json') if study else OUT
    dest.write_text(raw)
    assert json.loads(dest.read_text()) == json.loads(raw)
    print(dest, sha256(dest.read_bytes()).hexdigest(), flush=True)


if __name__=='__main__':
    main()
