"""Replay the three locked hand panels through the sealed reader.

Run .venv/bin/python -IB pretrain/round028/hand/integrated.py PATH_TO_PLAYER
Requires Python 3.12+ for function-local observation without wrapping the reader.
"""
from collections import Counter
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
import json
import os
import sys

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parents[1] / 'round027/travel'
CHECK = '00b54a9ae389e749d0c4cc7eea49cb075bd64bb89e4fa0818c0e3802580c9f06'
OLD = '94a2e3ad18ded85a105070b68b08bcf5bf8d72118cdc155aa4f8ec098067e1aa'


def read(path, lock=None):
    raw = path.read_bytes()
    if lock:
        assert sha256(raw).hexdigest() == lock, path
    return json.loads(raw)


def sealed(path):
    meta = read(path/'r028/manifest.json')
    assert meta['entry'] == 'reader.round028'
    assert sha256(json.dumps(meta['files'],sort_keys=True).encode()).hexdigest() == meta['sha256']
    for name, lock in meta['files'].items():
        assert sha256((path/name).read_bytes()).hexdigest() == lock, name
    return meta


def panels(meta):
    checked = read(HERE/'checks.json', CHECK)['results']
    past = read(PRIOR/'confirmed.json', OLD)
    old = [dict(item,group=g) for g in ('pilot','fresh','controls') for item in past[g]]
    for group, design in [('old',None),('new','frozen'),('clauses','additional')]:
        values = read(HERE/(group+'.json'),checked[group]['hash'])
        if design:
            specs = read(HERE/(design+'.json'),values['lock'])['items']
        else:
            assert values['lock'] == meta['files']['r028/hand/hand28.py']
            specs = old
        for spec, row in zip(specs,values['rows'],strict=True):
            assert (spec['name'],spec['group'],spec['cfg']['seed']) == (row['name'],row['group'],row['seed'])
            yield group, spec['cfg'], row


@contextmanager
def observe(hand, wait):
    """Capture the actual planner inputs. No solver or player functions are replaced."""
    monitor = sys.monitoring
    slot = next(n for n in range(6) if monitor.get_tool(n) is None)
    calls = []
    def enter(code, offset):
        args = sys._getframe(1).f_locals
        if code is wait.__code__:
            calls.append(('wait',))
        else:
            from r024.ledger24 import fingerprint
            calls.append(('hand',args['allow_wait'],tuple(args['clauses']),
                          fingerprint(args['base']['fingering']['assignments'])))
    monitor.use_tool_id(slot,'R028 hand replay')
    try:
        monitor.register_callback(slot,monitor.events.PY_START,enter)
        for f in (hand,wait):
            monitor.set_local_events(slot,f.__code__,monitor.events.PY_START)
        yield calls
    finally:
        for f in (hand,wait):
            monitor.set_local_events(slot,f.__code__,0)
        monitor.register_callback(slot,monitor.events.PY_START,None)
        monitor.free_tool_id(slot)


def play(cfg,calls):
    import reader,keyaudit,substitution15
    from r024.ledger24 import fingerprint
    calls.clear()
    p = reader.chains(**cfg)
    data = reader.verified28(p)
    decoded = keyaudit.decode(data)
    view = reader.performance(p)
    trace = p['round024']
    assert trace['model']=='R028' and p['key']==cfg['key'] and p['seed']==cfg['seed']
    assert view['midi']==trace['sha256']==sha256(data).hexdigest()
    assert keyaudit.scan(*decoded)['passed']
    assert decoded[2]==960 and substitution15.verify(*decoded,p['fingering']['assignments'])
    physical = view['summary']['physical']
    assert not physical['missing'] and not physical['unresolved_exact']
    if cfg.get('breath'):
        assert calls==[('wait',)]
    elif not cfg.get('anticipate',True) or any(k in cfg for k in
             ('study','remember','opening','upper','repeat','stroke','pince')):
        assert calls==[]
    else:
        assert len(calls)==1 and calls[0][:3]==('hand',False,tuple(cfg.get('clauses',())))
        assert (calls[0][3]!=fingerprint(p['fingering']['assignments']))==('hand28' in trace)
    return p, decoded, view


def compare(before,after,row):
    """Check exact notes and exact fingers separately, including every earlier contact."""
    from r024.physical import physical24
    a, decoded, va = before
    b, changed, vb = after
    assert va['midi']==row['original'] and vb['midi']==row['result']
    assert all(a[k]==b[k] for k in ('registration','instrument','seed','bass','key','meter',
                                    'structure','expanded','cadential','counterpoint'))
    i = row['chosen']
    marks = [v['event'] for v in row['boundaries']]
    left = physical24.analyze(a,decoded,clauses=marks)
    right = physical24.analyze(b,changed,clauses=marks)
    assert physical24.guard(left,right,i,strict=True)['passed']
    join = left['joins'][i-1]
    cut = join['tick']
    ticks = row['out']['wait_ticks']
    end = round((a['bass'][i][1]+a['bass'][i][2])*960)
    def shift(t,h):
        return t+ticks if h==2 and cut<=t<end else t
    assert decoded[1:]==changed[1:]
    assert sorted((shift(t,h),u,m,h) for t,u,m,h in decoded[0])==changed[0]
    if ticks:
        wait = b['round024']['wait27']
        assert wait['source']==row['original'] and wait['selected'] and wait['event']==i
        assert wait['cut']==cut and wait['shift_ticks']==ticks and vb['joins'][i-1]['R']['breath']
    else:
        assert all(a[k]==b[k] for k in ('actions','trajectory','voicelines'))
    actual = []
    expected = {(t,m,f):g for t,m,f,g in row['out']['fingers']}
    for n in a['fingering']['assignments']:
        t,m,f = n['tick'],n['pitch'],n['finger']
        target = expected.pop((t,m,f),None) if n['track']==2 else None
        if target is not None:
            assert t>=cut and 'transfer' not in n and not ticks and f!=target
        actual.append(dict(n,tick=shift(t,n['track']),finger=f if target is None else target))
    order = lambda n: (n['tick'],n['end'],n['pitch'],n['track'])
    assert not expected and sorted(actual,key=order)==sorted(b['fingering']['assignments'],key=order)
    assert all(x==y for x,y in zip(left['contacts'],right['contacts'],strict=True)
               if x['hand']=='L' or x['tick']<cut)
    lower = 0
    for x,y in zip(left['joins'],right['joins'],strict=True):
        assert x['L']==y['L'] and x['R']['held']==y['R']['held'] and x['obligations']==y['obligations']
        m,n = x['R']['min_margin_ms'], y['R']['min_margin_ms']
        if x['event']==i:
            assert row['margin']==[m,n] and 0<=m<10 and n>=m+10-1.e-7
            assert [v['joins'][i-1]['R']['min_margin_ms'] for v in (va,vb)]==[m,n]
        elif m is not None and n is not None and n<m-1.e-7:
            assert x['event']>i and n>=10
            lower+=1
    assert lower==row['out']['later_lower']
    return dict(name=row['name'],seed=row['seed'],event=i,margin_ms=row['margin'],
                held=join['R']['held'],later_lower=lower,assignments=row['out']['fingers'],
                shift_ticks=ticks,original=va['midi'],played=vb['midi'])


def controls(cfg,base,calls):
    """Exercise all bypasses on an otherwise selected positive."""
    options = [dict(study=dict(mode='cadence')),dict(remember={'trace':True}),dict(upper='trace'),
               dict(stroke={'mode':'passing'}),dict(pince={}),dict(repeat={'trace':True}),
               dict(opening={'mode':'long'}),dict(breath=True),dict(anticipate=False)]
    for extra in options:
        p,_,view = play(dict(cfg,**extra),calls)
        assert not {'hand28','wait27'} & p['round024'].keys()
        assert view['midi']==base[2]['midi']
        assert p['fingering']['assignments']==base[0]['fingering']['assignments']
    return dict(seed=cfg['seed'],midi=base[2]['midi'],matched=options)


def main(player):
    assert __debug__
    meta = sealed(player)
    items = list(panels(meta))
    os.chdir(player)
    sys.path.insert(0,str(player))
    import reader
    from r028.hand import hand28
    from r027.travel import wait27
    from r024.ledger24 import fingerprint
    assert reader.chains is reader.round028 and Path(reader.__file__).resolve()==player/'reader.py'
    report = dict(player=meta['sha256'],lock=CHECK,panels={},fingers=[],breath=[],controls=None)
    with observe(hand28.plan,wait27.plan) as calls:
        for index,(group,cfg,row) in enumerate(items,1):
            counts = report['panels'].setdefault(group,Counter())
            try:
                result = play(cfg,calls)
                trace = result[0]['round024']
                assert trace['sha256']==row['original'] and 'wait27' not in trace
                counts['original_midi']+=1
                if row['status']=='fingers':
                    assert json.loads(json.dumps(trace['hand28']))==dict(row['report'][-1],source=row['original'])
                    original = calls[0][3]
                    base = play(dict(cfg,study={'mode':'cadence'}),calls)
                    assert original==fingerprint(base[0]['fingering']['assignments'])
                    assert 'hand28' not in base[0]['round024']
                    report['fingers'].append(compare(base,result,row))
                    counts['fingers']+=1
                    if report['controls'] is None:
                        report['controls']=controls(cfg,base,calls)
                else:
                    assert 'hand28' not in trace
                    counts['same_fingers']+=1
                    if row['status']=='wait':
                        alt = play(dict(cfg,breath=True),calls)
                        assert 'hand28' not in alt[0]['round024']
                        report['breath'].append(compare(result,alt,row))
                        counts['explicit_wait']+=1
                if index%20==0:
                    print(index,group,dict(counts),flush=True)
            except Exception:
                print(index,group,row['name'],row['seed'],flush=True)
                raise
    assert len(items)==212 and len(report['fingers'])==8 and len(report['breath'])==5
    assert sealed(player)==meta
    report['totals']=sum(report['panels'].values(),Counter())
    print(report['totals'])
    (HERE/'integrated.json').write_text(json.dumps(report,sort_keys=True,indent=1,allow_nan=False)+'\n')


if __name__=='__main__':
    main(Path(sys.argv[1]).resolve())
