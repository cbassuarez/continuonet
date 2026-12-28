"""Sealed independent native comparison on repeated basses.

Use all final MIDDLE.md environment exports, one fresh process per mount.
Run .venv/bin/python -IB dev/practice/balance_returns.py issue [--session PREFIX]
first without any balance option, then with each candidate's flags.
Run .venv/bin/python -IB dev/practice/balance_returns.py compare PREFIX
to use the common balance comparator in this panel's own directory.
"""
import argparse
from collections import Counter
from contextlib import redirect_stdout
from fractions import Fraction
from hashlib import sha256
from io import StringIO
import json
import os
from pathlib import Path
import re
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / 'local/instrument_practice/balance/returns'
sys.path.insert(0,str(HERE))
from balance_panel import BASE, PIN

CONTROL = '277450ee2fbc8792c05987f2e2951f4f6761becf8d602c931650b648e8f672a1'
FIRST = '6ec1ec74809a36e03765de9076e0b0b78b595eb56241771db15e5ad9444f2717'
SEEDS = range(73740,73800)
AMOUNTS = (.25,.5,.75,1.)


def digest(obj):
    return sha256(json.dumps(obj,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def store(path, obj):
    tmp = path.with_suffix('.partial')
    tmp.write_text(json.dumps(obj,separators=(',',':'),allow_nan=False)+'\n')
    tmp.replace(path)


def exercises():
    # Tonic, scale degrees I-VI in the actual bass register, tonic pitch class.
    scales = (
        ('D',  ('D3','E3','F#3','G2','A2','B2'), 2),
        ('A',  ('A2','B2','C#3','D3','E3','F#3'), 9),
        ('Eb', ('Eb3','F3','G2','Ab2','Bb2','C3'), 3),
        ('G',  ('G2','A2','B2','C3','D3','E3'), 7),
        ('Am', ('A2','B2','C3','D3','E3','F3'), 9),
        ('Cm', ('C3','D3','Eb3','F3','G2','Ab2'), 0),
    )
    meters = ('2/2','6/8','3/2','3/4','6/4','4/4')
    tempi = (69,48,97,57,109,82)
    patterns = ((1,1,1),(1,2,1),(1,1,1,1),(2,1,1),(1,1,2,1),(1,1,1,2))
    for seed in SEEDS:
        variation, j = divmod(seed-SEEDS.start,len(scales))
        key, notes, tonic = scales[j]
        minor = key.endswith('m')
        steps = (0,2,3,5,7,8) if minor else (0,2,4,5,7,9)
        major = {3,6} if minor else {1,4,5}
        def roles(degree):
            root = (tonic+steps[degree-1])%12
            return dict(root=root,third=(root+(4 if degree in major else 3))%12,fifth=(root+7)%12)
        def chord(degree,bars=1,figure='53'):
            return f'{notes[degree-1]}:{figure}*{bars*width}'

        target = (1,4,3 if minor else 5,6)[variation//2%4]
        if variation>=8:
            target = (1,4,6)[j%3]
        group = ('light' if variation==9 else 'changed' if variation==8 else
                 'repeated' if target==1 else 'non-tonic')
        meter = meters[(j+variation)%6]
        width = int(4*Fraction(meter))
        bpm = tempi[(j+2*variation)%6]
        pattern = patterns[(j+variation*5)%6]
        approach, exit_degree = {
            1: (6,4) if variation%2 else (4,6), 4: (6,1) if variation%2 else (1,6),
            3: (1,4), 5: (4,1) if variation%2 else (1,4),
            6: (4,1) if variation%2 else (1,4)
        }[target]
        lead = [chord(approach,1+variation%2)]
        chain = [chord(target,n) for n in pattern]
        changed = [chord(target,1,'4-3')] if group=='changed' else []
        tail = [chord(exit_degree,2-variation%2), chord(5,1,'#3' if minor else '7'),
                notes[0]+'*'+str(width)]
        first, stop = len(lead), len(lead)+len(chain)
        neighbours = {str(0):roles(approach),str(stop+len(changed)):roles(exit_degree)}
        for amount in AMOUNTS:
            cfg = dict(text=' | '.join(lead+chain+changed+tail),meter=meter,key=key,
                       style='air',instrument='harpsichord',timing='micro',bpm=bpm,tries=1,
                       passes=1,seed=seed,silent=[],school='diruta',closing='key',florid=amount)
            if group=='light':
                cfg['light'] = list(range(first,stop))
            yield dict(name=f'{seed}-{group}-{int(amount*100)}',group=group,seed=seed,cfg=cfg,
                       roles=roles(target), first=first,stop=stop,degree=target,
                       adjacent=neighbours,changedFigure=stop if changed else None)


def inputs():
    rows = list(exercises())
    assert len(rows)==len({r['name'] for r in rows})==len(SEEDS)*len(AMOUNTS)
    assert len({(r['cfg']['key'],r['cfg']['text'],r['group']) for r in rows})==len(SEEDS)
    return rows


def capture(api, test):
    import figures
    from passage_audit import capture as issued
    c = test['cfg']
    written = figures.read(c['text'],c['key'],float(4*Fraction(c['meter'])))
    hosts = [s for s in written['slots'] if test['first']<=s.event<test['stop']]
    assert len(hosts)==test['stop']-test['first']>=3
    assert len({s.b for s in hosts})==1
    for s in written['slots']:
        if s in hosts:
            target = test['roles']
        elif str(s.event) in test['adjacent']:
            target = test['adjacent'][str(s.event)]
        else:
            continue
        assert s.text=='53' and not s.part and s.b%12==target['root']
        assert set(s.pcs)==set(target.values())
    reader, realize = api['reader'],api['realize']
    chains = reader.chains
    plans, wire = [], {}
    def observe(**kw):
        plan = chains(**kw)
        plans.append(plan)
        return plan
    def issue(payload):
        response = realize(payload)
        wire.update(json.loads(response))
        return response
    with patch.object(reader,'chains',observe):
        result = issued(dict(api,realize=issue),c)
    assert result['played']==test['seed']==c['seed'] and c['seed'] in SEEDS
    assert result['score']==written['events']
    notes = wire['notes']
    for n, (m,on,off,tag) in zip(result['contacts'],notes,strict=True):
        assert (n['m'],n['on'],n['off'])==(m,on,off)
        n['tag']=tag
    plan = plans[-1]
    fingers = {(f['tick'],f['pitch'],f['hand']):f for f in plan['fingering']['assignments']}
    for n in result['contacts']:
        f = fingers[n['tick'],n['m'],n['hand']]
        n['finger'] = f['finger']
        n['transfer'] = f.get('transfer')
    return dict(test,**result,begin=result['bass'][test['first']],end=result['bass'][test['stop']],
                issued=len(notes),length=wire['length'],wireSHA256=digest(notes),
                tempoSHA256=digest([t['mpb'] for t in plan['trajectory']]))


def issue(prefix):
    import preview, form_test
    flags = {k.removeprefix('CONTINUONET_'):v for k,v in os.environ.items()
             if k.startswith('CONTINUONET_') and v.isdigit()}
    assert all(flags.get(k)==str(v) for k,v in BASE.items())
    tests = inputs()
    destination = OUT/'panel'
    destination.mkdir(parents=True, exist_ok=True)
    seal = OUT/'inputs.sha256'
    if not seal.exists():
        seal.write_text(digest(tests)+'\n')
    assert seal.read_text().strip()==digest(tests)
    files, meta = preview.snapshot()
    assert meta['checkpoint']==PIN
    hashes = {k:sha256(v).hexdigest() for k,v in files.items() if k!='checkpoint.json'}
    resources = digest(hashes)
    session = meta['session']
    if prefix and not session.startswith(prefix):
        raise ValueError('Unexpected session '+session)
    print('Native session',session,'resources',resources,flush=True)
    if not preview.BALANCE:
        assert resources==CONTROL
    if session.startswith('0a1a9fce3b81'):
        assert resources==FIRST
    with patch.object(preview,'snapshot',return_value=(files,meta)):
        api = form_test.bridge()
    rows = []
    report = dict(session=session,checkpoint=PIN,flags=flags,resources=resources,
                  inputsSHA256=digest(tests),rows=rows)
    output = destination / (session[:12]+'.json')
    for i,test in enumerate(tests,1):
        try:
            rows.append(capture(api,test))
        except ValueError as exc:
            rows.append(dict(test,error=str(exc)))
        if not i%40:
            print('Checked',i,'requests',flush=True)
    store(output,report)
    if resources==CONTROL:
        (OUT/'reference.txt').write_text(session+'\n')
    print('Complete',output)


def load(prefix):
    if not re.fullmatch(r'[0-9a-f]{12,64}',prefix):
        raise ValueError('Use at least 12 hexadecimal digits')
    f = OUT/'panel'/(prefix[:12]+'.json')
    report = json.loads(f.read_bytes())
    assert report['session'].startswith(prefix) and report['checkpoint']==PIN
    rows = report.pop('rows')
    tests = inputs()
    assert report['inputsSHA256']==digest(tests)==(OUT/'inputs.sha256').read_text().strip()
    for row,test in zip(rows,tests,strict=True):
        assert {k:row[k] for k in test}==test
        if 'error' in row:
            continue
        assert row['issued']==row['verified']==len(row['contacts'])
        assert digest([[n['m'],n['on'],n['off'],n['tag']] for n in row['contacts']])==row['wireSHA256']
        assert row['begin']==row['bass'][row['first']] and row['end']==row['bass'][row['stop']]
    return dict(report,panelSHA256=sha256(f.read_bytes()).hexdigest()),{r['name']:r for r in rows}


def compare(prefix):
    import balance_compare as common
    control = (OUT/'reference.txt').read_text().strip()
    base, old = load(control)
    trial, new = load(prefix)
    assert base['resources']==CONTROL and base['inputsSHA256']==trial['inputsSHA256']
    unavailable = {k:[a.get('error'),new[k].get('error')] for k,a in old.items()
                   if 'error' in a or 'error' in new[k]}
    def panel(session):
        meta, rows = (base,old) if session==control else (trial,new)
        return meta, {k:r for k,r in rows.items() if k not in unavailable}
    def surrounding(row,event):
        roles = row['adjacent'].get(str(event))
        if roles:
            return dict(begin=row['bass'][event],end=row['bass'][event+1],roles=roles)
    def checked(left,right):
        issues, splits = validate(left,right)
        if left['tempoSHA256']!=right['tempoSHA256']:
            issues.append('tempo changed')
        for split in splits:
            original, = [n for n in left['contacts'] if n['m']==split['m'] and
                         n['hand']=='R' and n['tick']<split['tick']<n['end']]
            renewed, = [n for n in right['contacts'] if n['m']==split['m'] and
                        n['hand']=='R' and n['tick']==split['tick']]
            if (original['finger']!=renewed['finger'] or original['transfer'] is not None
                    or renewed['transfer'] is not None):
                issues.append('different finger or transfer')
        return issues, splits
    validate = common.violations
    # Reuse the original pair, gate and sample measurements. Adapt only
    # panel selection, the labelled neighbouring chords and extra hand checks.
    with patch.multiple(common, BASE=OUT, REFERENCE=control, panel=panel,
                        surrounding=surrounding, violations=checked), redirect_stdout(StringIO()):
        common.compare(prefix,True)
    f = OUT/'compare'/(prefix[:12]+'.json')
    report = json.loads(f.read_bytes())
    report.update(unavailable=unavailable,
                  requestCount=len(old), distinctSeeds=len(SEEDS),
                  checked='native tempo, issued schedule, split finger and explicit chord roles')
    active = []
    for r in report['rows']:
        r['degree'] = old[r['name']]['degree']
        r['seed'] = old[r['name']]['seed']
        if r['group'] in ('repeated','non-tonic'):
            active.append(dict(r,timings={int(k):v for k,v in r['timings'].items()}))
    # The original comparator's amount groups contain tonic requests alone.
    # Report the complete transfer set separately without mixing controls in.
    report['active'] = dict(all=common.summarize(active),
        levels={str(level):common.summarize([r for r in active if r['amount']==level])
                for level in AMOUNTS},
        degrees={str(d):common.summarize([r for r in active if r['degree']==d])
                 for d in sorted({r['degree'] for r in active})},
        partners={kind:common.summarize([r for r in active if any(
            s['place']=='principal' and s['kind']==kind for s in r['splits'])])
            for kind in ('group','pair','handoff')})
    store(f,report)
    assert all(bool(x)==bool(y) for x,y in unavailable.values())
    print('Compared sealed requests',f)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Run with assertions enabled')
    cli = argparse.ArgumentParser(description=__doc__)
    modes = cli.add_subparsers(dest='mode',required=True)
    modes.add_parser('issue').add_argument('--session')
    modes.add_parser('compare').add_argument('session')
    args = cli.parse_args()
    (issue if args.mode=='issue' else compare)(args.session)
