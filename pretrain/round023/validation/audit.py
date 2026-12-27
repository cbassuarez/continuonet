"""Run with .venv/bin/python -IB pretrain/round023/validation/audit.py PACKAGE [--saved]"""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from hashlib import sha256
from itertools import product
import json
import os
from pathlib import Path
import sys
import tempfile
from time import monotonic
from zipfile import ZipFile

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'local/round023/validation'
SCHOOLS = ('continuo', 'diruta', 'santamaria', 'couperin')
INSTRUMENTS = ('harpsichord', 'organ')
AMOUNTS = (0, .5, 1)
BASE = dict(text='G2:53*3 | Bb2:6*3 | C3*3 | D3:4-#*3', key='Gm',
            meter=3, bpm=84, timing='micro', closing='key', seed=230571,
            passes=2, finish='G2:53*3')


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()


def fresh():
    for school, instrument, amount in product(SCHOOLS, INSTRUMENTS, AMOUNTS):
        yield 'matrix', f'{school}/{instrument}/{amount}', dict(
            BASE, school=school, instrument=instrument, florid=amount)
    for instrument in INSTRUMENTS:
        yield 'mask', instrument, dict(BASE, instrument=instrument, light=[1,3,5])
    yield 'repeat', 'continuo/harpsichord/1', dict(
        BASE, school='continuo', instrument='harpsichord', florid=1)
    for degree, third in (('V','85n3'), ('v','853')):
        yield 'arrival', degree, dict(text='C3*2 F2:6*2 | Ab2:763*2 G2:'+third+'*2',
            key='Cm', meter=4, bpm=76, seed=71102, instrument='harpsichord',
            timing='micro', closing='key', passes=1, study={'mode':'cadence'})
    yield 'meter', '6/8', dict(text='A2*1.5 C3*1.5 | D3*1.5 F3:6*1.5 | E3:54-5#3*3 | A2*3',
        key='Am', meter='6/8', bpm=78, seed=71102, passes=1, instrument='organ')


def saved(paths):
    for path in paths:
        for number, row in enumerate(json.loads(path.read_text())['results']):
            yield path.stem, f"{number}/{row['name']}/{row['phase']}", row['config']


def modes():
    for labels, key, text, bpm, seed in (
        (('reference','plain','duration','cadence'),'Cm','C3*2 F2:6*2 | Ab2:763*2 G2:85n3*2',76,71102),
        (('near','shift','thin','breath','choose','cross'),'Dm',
         'D3*4 | Bb2*4 | A2:5#3*4 | D3*4 | F3*4 | G2*4 | A2:5#3*4 | D3*4',80,6),
        (('up','down','rasgueado'),'C','C3*4 | F3*4 | G3*4 | C3*4',78,71104)):
        for mode in labels:
            yield 'modes',mode,dict(key=key,text=text,bpm=bpm,seed=seed,meter=4,passes=1,
                timing='auto' if key=='C' else 'micro',study=dict(mode=mode,event=4))


def schools():
    for instrument,seed,school in product(INSTRUMENTS,range(230572,230580),('diruta','santamaria')):
        yield 'schools',f'{instrument}/{seed}/{school}',dict(
            BASE,instrument=instrument,school=school,seed=seed,florid=1)


def requests(cases):
    for panel, label, source in cases:
        config = dict(source)
        tries = config.pop('tries', 1)
        edits = {k:config.pop(k) for k in ('silent','hands') if k in config}
        yield dict(panel=panel, label=label, config=config, tries=tries, request=digest(config),
                   post_edits={k:v for k,v in edits.items() if v})


def load(directory):
    global reader, keyaudit, figcheck, figures, record, substitution15
    os.chdir(directory)
    sys.path.insert(0, str(directory))
    import reader, keyaudit, figcheck, figures, record, substitution15
    for module in (reader,keyaudit,figcheck,figures,record,substitution15):
        assert Path(module.__file__).resolve().parent == directory, module.__file__
    assert reader.chains is reader.continuo is reader.round023, 'public entry points differ'


def mask(c):
    def count(text):
        return sum(1 + token.count('-') for token in text.replace('|',' ').split())
    each = count(c['text'])
    body = each*c.get('passes',1)
    size = body+count(c.get('finish') or '')
    light = set(c.get('light') or [])
    draws = np.random.default_rng([c['seed'],5]).random(size)
    omit = [i for i,u in enumerate(draws) if u >= c.get('florid',1)
            or (i%each if i<body else each+i-body) in light]
    return size, omit


def inspect(c, p):
    trace = p['round023']
    expected = dict(model='R023', seed=c['seed'], school=c.get('school','continuo'),
                    instrument=c.get('instrument','harpsichord'),
                    florid=c.get('florid',1), mode=(c.get('study') or {}).get('mode','cadence'))
    for k,v in expected.items():
        assert trace[k] == v, (k,trace[k],v)
    assert p['right']=='ornaments' and p['mr06']['seed']==p['seed']==c['seed'], 'wrong player or seed'
    assert p['mr06']['mode']=='free' and p['mr09']['policy']=='mr09'
    assert p['instrument']==expected['instrument'] and p['key']==c['key']
    assert p['bpm']==c['bpm'] and p['timing_mode']==c.get('timing','auto')
    size,omit = mask(c)
    assert len(p['structure'])==size and sorted(trace['omit'])==omit, ('mask',trace['omit'],omit)
    forks = [v['fork']['school'] for v in p['voicelines'] if 'fork' in v]
    assert all(s==expected['school'] for s in forks), ('ornament practice',forks)

    # Work from verified bytes, never from the generator's literal-check totals.
    midi = reader.verified23(p)
    assert sha256(midi).hexdigest()==trace['sha256']
    notes, tempo, ppq = keyaudit.decode(midi)
    assert ppq==960 and len(notes)==len(set(notes))
    assert notes==sorted((round(n['on']*ppq), round(n['end']*ppq), n['m'],
                          0 if n['bass'] else 1 if n['hand']=='L' else 2) for n in p['actions'])
    assert all(n['hand'] in ('L','R') and (not n['bass'] or n['hand']=='L') for n in p['actions'])
    assert substitution15.verify(notes,tempo,ppq,p['fingering']['assignments']), 'fingering'
    check = keyaudit.scan(notes,tempo,ppq)
    assert check['passed'], check['violations'][:2]

    # Expand the requested score independently of p['expanded'] and p['events'].
    blocks = [c['text']]*c.get('passes',1)
    if c.get('finish'):
        blocks.append(c['finish'])
    line = ' | '.join(blocks)
    expected_score = figures.read(line,c['key'])
    assert expected_score['events']==p['bass'] and expected_score['length']==p['length'], 'score changed'
    assert expected_score['sig']==p['sig']
    actual = [(m,a/ppq,(b-a)/ppq,int(h==0)) for a,b,m,h in notes]
    proof = figcheck.check(line,p['sig'],actual,.01)
    assert proof['bass']['pitches_and_onsets_match'] and not proof['misses'], proof['misses'][:2]
    assert tempo==[(round(t*ppq),s['mpb']) for (_,t,_,_),s
                   in zip(p['bass'],p['trajectory'],strict=True)], 'tempo mismatch'
    clock, seconds = keyaudit.clock(tempo), record.clock(p)[1]
    ticks = {t for a,b,_,_ in notes for t in (a,b)} | {round(p['length']*ppq)}
    assert max(abs(clock(t)/(ppq*1e6)-seconds(t/ppq)) for t in ticks) < 1e-8

    left = [n for n in notes if n[3]==1]
    right = [n for n in notes if n[3]==2]
    gaps = [abs(k-m) for a,b,m,_ in left for x,y,k,h in notes
            if h==0 and max(a,x)<min(b,y)]
    kinds = Counter(n['kind'] for n in p['actions'] if n['hand']=='R' and n['i'] in omit)
    details = trace['details']
    declined = [row['declined'] for row in details.get('attempts',{}).values() if 'declined' in row]
    declined += [str(x) for k in ('errors','declines') for x in details.get(k,[])]
    return dict(**expected, sha256=trace['sha256'], slots=size, omit=omit,
                changed=trace['changed'], reason=details.get('reason'), declined_offers=declined,
                omitted_actions=dict(kinds), school_forks=len(forks), hits=proof['hits'],
                seconds=round(seconds(p['length']),6), bass=len(p['bass']),
                left_extra=len(left), min_left_gap=min(gaps,default=None),
                right=len(right), right_sha=digest(right), left_sha=digest(left),
                clock_sha=digest(tempo), notes=len(notes))


def run(row):
    began = monotonic()
    row['attempts'] = []
    for offset in range(row['tries']):
        cfg = dict(row['config'], seed=row['config']['seed']+offset)
        trial = dict(seed=cfg['seed'])
        row['attempts'].append(trial)
        try:
            p = reader.round023(**cfg)
        except reader.NoReading as exc:
            trial['decline'] = f'{type(exc).__name__}: {exc}'[-1200:]
            trial['stages'] = [r.get('stage') for r in exc.args[1]] if len(exc.args)>1 else []
            continue
        except Exception as exc:
            row['failure'] = f'{type(exc).__name__}: {exc}'[-1200:]
            break
        try:
            row['out'] = inspect(cfg,p)
            if row['panel']=='repeat':
                changed = deepcopy(p)
                changed['actions'][0]['m'] += 1
                try:
                    reader.verified23(changed)
                except ValueError:
                    row['rejected_mutation'] = True
                else:
                    raise AssertionError('changed performance accepted')
        except Exception:
            import traceback
            row['failure'] = traceback.format_exc(limit=3)[-1200:]
        break
    else:
        row['failure'] = 'No verified reading within allowed seeds'
    row['ms'] = round(1000*(monotonic()-began))
    return row


def duplicates(rows,field):
    groups = defaultdict(list)
    for i,row in enumerate(rows):
        if field=='request' or 'out' in row:
            groups[row['request'] if field=='request' else row['out'][field]].append(i)
    return [v for v in groups.values() if len(v)>1]


def summarize(rows):
    accepted = [r['out'] for r in rows if 'out' in r and 'failure' not in r]
    panel = [r['out'] for r in rows if r['panel']=='matrix' and 'out' in r]
    distinct = lambda group: len({r['right_sha'] for r in group})
    groups = defaultdict(list)
    for row in rows:
        groups[row['panel']].append(row)
    panels = {name:dict(total=len(group), passed=sum('failure' not in r for r in group),
                       first_seed=sum('failure' not in r and len(r['attempts'])==1 for r in group),
                       failed_seeds=sum('decline' in t for r in group for t in r['attempts']))
              for name,group in groups.items()}
    by_mode = defaultdict(Counter)
    for row in rows:
        part = by_mode[(row['config'].get('study') or {}).get('mode','cadence')]
        part['requests'] += 1
        part['failed'] += 'failure' in row
        part['failed_seeds'] += sum('decline' in t for t in row['attempts'])
        part['changed'] += bool(row.get('out',{}).get('changed'))
        part['declined_offers'] += len(row.get('out',{}).get('declined_offers',[]))
    pairs = defaultdict(list)
    for row in groups.get('schools',[]):
        pairs[row['label'].rsplit('/',1)[0]].append(row)
    contrasts = {}
    for name,group in pairs.items():
        if len(group)!=2 or any('failure' in r for r in group):
            contrasts[name] = 'incomplete'
            continue
        a,b = (r['out'] for r in group)
        contrasts[name] = [k for k in ('right_sha','left_sha','clock_sha','sha256') if a[k]!=b[k]]
    attacks = Counter()
    offenders = []
    for i,row in enumerate(rows):
        if 'out' not in row:
            continue
        kinds = row['out']['omitted_actions']
        attacks.update(kinds)
        if set(kinds)-{'resolution','place','spread'}:
            offenders.append(i)
    omissions = dict(masked_requests=sum(bool(r['omit']) for r in accepted),
                     slots=sum(len(r['omit']) for r in accepted), attacks=attacks,
                     offending_rows=offenders)
    return dict(total=len(rows), verified=len(accepted),panels=panels,modes=by_mode,
        omissions=omissions,
        school_contrasts=contrasts,
        stages=Counter(s for r in rows for t in r['attempts'] for s in t.get('stages',[])),
        min_left_gap=min((r['min_left_gap'] for r in accepted if r['min_left_gap'] is not None),default=None),
        failed_seeds=sum('decline' in t for r in rows for t in r['attempts']),
        post_edits=sum(bool(r['post_edits']) for r in rows),
        duplicate_requests=duplicates(rows,'request'), duplicate_midi=duplicates(rows,'sha256'),
        models=dict(Counter(r['model'] for r in accepted)),
        distinct_right_by_amount={i:{a:distinct(r for r in panel if r['instrument']==i and r['florid']==a)
                                   for a in AMOUNTS} for i in INSTRUMENTS},
        distinct_right_by_school={i:{s:distinct(r for r in panel if r['instrument']==i and r['school']==s)
                                   for s in SCHOOLS} for i in INSTRUMENTS},
        counts={k:sum(r[k] for r in accepted) for k in ('bass','left_extra','right','hits','school_forks')})


def negative():
    rejected = {}
    for name,change in [('school',dict(school='invalid')),('figure',dict(text='G2:22*3'))]:
        try:
            reader.round023(**dict(BASE,**change))
        except (ValueError,RuntimeError,reader.NoReading) as exc:
            rejected[name]=f'{type(exc).__name__}: {exc}'[-400:]
    return rejected


def audit(directory,args):
    source = {p.relative_to(directory).as_posix():sha256(p.read_bytes()).hexdigest()
              for p in sorted(directory.rglob('*')) if p.is_file() and '__pycache__' not in p.parts}
    manifest = 'r023/manifest.json'
    if manifest in source:
        del source[manifest]
        assert json.loads((directory/manifest).read_text())['sha256']==digest(source), 'changed package'
    identity = digest(source)
    paths = args.panel
    if args.saved:
        paths.extend(ROOT/'local/round022/coverage'/('5c20f7b46386-71102'+s+'.json')
                     for s in ('','-mixed'))
    cases = list(requests(fresh())) + list(requests(saved(paths)))
    if args.modes:
        cases.extend(requests(modes()))
    if args.schools:
        cases.extend(requests(schools()))
    report = dict(model=identity, sources={str(p):sha256(p.read_bytes()).hexdigest() for p in paths},
                  rows=[])
    path = OUT/(identity[:12]+('-full' if paths else '-fresh')+('-modes' if args.modes else '')
                +('-schools' if args.schools else '')+'.json')
    load(directory)
    report['rejected'] = negative()
    rows = report['rows']
    print('Auditing',identity,len(cases),'requests',path,flush=True)
    with ProcessPoolExecutor(args.jobs,initializer=load,initargs=(directory,)) as pool:
        for row in pool.map(run,cases):
            rows.append(row)
            if 'failure' in row:
                print('FAIL',row['label'],row['failure'],row['attempts'][-1],flush=True)
            if len(rows)%10==0 or len(rows)==len(cases):
                print(len(rows),'/',len(cases),'failed',sum('failure' in r for r in rows),flush=True)
                path.write_text(json.dumps(report,indent=2)+'\n')
    report['summary'] = summary = summarize(rows)
    trials = [r.get('out',{}).get('sha256') for r in rows if r['label']=='continuo/harpsichord/1']
    summary['deterministic'] = len(trials)==2 and bool(trials[0]) and trials[0]==trials[1]
    path.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(summary,indent=2))
    return int(summary['verified']!=len(cases) or not summary['deterministic'] or
               len(report['rejected'])!=2 or bool(summary['omissions']['offending_rows']))


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('package',type=Path)
    parser.add_argument('--saved',action='store_true',help='also replay the two local R022 score panels')
    parser.add_argument('--modes',action='store_true',help='also exercise all 13 study modes')
    parser.add_argument('--schools',action='store_true',help='also compare the 16 paired practice controls')
    parser.add_argument('--panel',action='append',default=[],type=Path,help='additional saved request report')
    parser.add_argument('--jobs',default=2,type=int,choices=range(1,5))
    args = parser.parse_args()
    OUT.mkdir(parents=True,exist_ok=True)
    directory = args.package.resolve()
    with tempfile.TemporaryDirectory(dir=OUT) as scratch:
        if directory.is_file():
            with ZipFile(directory) as archive:
                archive.extractall(scratch)
            directory = Path(scratch)
            if not (directory/'reader.py').is_file():
                directory, = [p.parent for p in directory.glob('*/reader.py')]
        assert (directory/'reader.py').is_file()
        raise SystemExit(audit(directory,args))
