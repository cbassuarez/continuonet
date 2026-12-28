"""Pair the native full performances, including any hand rejected after planning."""
from contextlib import nullcontext
from hashlib import sha256
from pathlib import Path
import json
import sys
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
from figure_test import check, measure, request, preview, LOCAL, load, SEEDS, AMOUNTS
from passage_audit import capture

OUT = LOCAL/'handoff'
CONTROL = '46c02730bdfe4975e0b6fbb6c465d5de31597a8a9df07fcaca6e06e05c26387d'
FILES = 'e58967dd7b7eb029597066a8e96d59ad87adc3d34426fbd002f0860391310ca3'


def pair(api, exercise, fn):
    reader, hook = api['reader'], api['handoff']
    native = reader.chains
    plans, audits = [], []
    def observe(**kw):
        p = native(**kw)
        plans.append(p)
        return p
    verify = hook.preserves
    def audit(base, trial, offers):
        safe = verify(base, trial, offers)
        audits.append(dict(safe=safe, offers=sorted(offers),
                           clock=[r['mpb'] for r in base['trajectory']] ==
                                 [r['mpb'] for r in trial['trajectory']],
                           counts=[len(p['actions']) for p in (base,trial)]))
        return safe
    with patch.object(reader,'chains',observe), patch.object(hook,'preserves',audit):
        with patch.object(hook,'policy',lambda *args:nullcontext()):
            base = fn(api, exercise)
            x = plans[-1]
        trial = fn(api, exercise)
        y = plans[-1]
    assert x['seed'] == y['seed'] == exercise['seed']
    assert x['bass'] == y['bass'] and x['structure'] == y['structure']
    assert [r['mpb'] for r in x['trajectory']] == [r['mpb'] for r in y['trajectory']]
    def indexed(p):
        return {(n['tick'],n['pitch'],n['hand']):n for n in p['fingering']['assignments']}
    a,b = indexed(x),indexed(y)
    assert a.keys() <= b.keys()
    before = [k for k in a if a[k]!=b[k]]
    additions = sorted(b.keys()-a.keys())
    assert len(additions)==len(before)
    # Independently undo only same-finger splits. No lost fifth, unrelated
    # transfer, collateral release, or changes elsewhere on either hand.
    remaining = set(additions)
    for key in before:
        t,m,h = key
        assert h=='R' and b[key]==dict(a[key],end=b[key]['end']) and b[key]['end']<a[key]['end']
        match = [k for k in remaining if k[1:]==(m,h) and b[key]['end']<k[0]<a[key]['end']
                 and b[k]==dict(a[key],tick=k[0])]
        assert len(match)==1 and 'transfer' not in a[key]
        u = match[0][0]
        chord = next(r for r in x['structure'] if r['t']*960<=u<(r['t']+r['d'])*960)
        assert m%12 == chord['degrees'][3] and chord['text'] in ('_','53')
        assert any(v%12==chord['degrees'][5] and h=='R' and 0<=u-z<=96
                   for z,v,h in a)
        remaining.remove(match[0])
    assert not remaining
    changed = x['round024']['sha256'] != y['round024']['sha256']
    assert changed == bool(additions)
    if changed:
        assert audits[-1]['safe']
    return dict(seed=exercise['seed'], level=exercise['florid'], control=base,
                trial=trial, attempts=audits, added=additions)


def rollback(api, cfg):
    h = api['handoff']
    with patch.object(h,'policy',lambda *args:nullcontext()):
        target = capture(api,cfg)['sha256']
    # Turn down only the added re-strike in the hand solver and check the
    # original key's end, offset, through and public reading survive.
    original = h.grips04.feasible
    count = []
    def refuse(p,i,events):
        if i==3 and events[-1][2]==65 and 11520<events[-1][0]<11670:
            count.append(True)
            return False
        return original(p,i,events)
    with patch.object(h.grips04, 'feasible', refuse):
        assert capture(api,cfg)['sha256']==target and count
    with patch.object(h,'preserves',return_value=False) as declined:
        assert capture(api,cfg)['sha256']==target and declined.called
    # Fail only the second solve. The original seed must still be delivered,
    # even when the outer bridge is allowed to try later seeds.
    native = api['reader'].chains.__wrapped__
    for error in (ValueError, AssertionError, IndexError, KeyError, RuntimeError, h.voice15.Blocked):
        calls = []
        def fail_trial(*args, **kw):
            calls.append(kw['seed'])
            if h.probing.get():
                return native(*args, **kw)
            if error is h.voice15.Blocked:
                raise error(3,'refused optional hand')
            raise error('refused optional hand')
        with patch.object(api['reader'],'chains',h.guarded(fail_trial)):
            assert capture(api,cfg)['sha256']==target
        assert calls==[cfg['seed']]*2
    assert not h.enabled.get() and not h.probing.get()


def main():
    assert __debug__ and preview.HANDOFF
    with patch.object(preview,'HANDOFF',False):
        files,identity=preview.snapshot()
        # Other sessions commit while this study runs. Check every resource
        # against the frozen control, excluding only the checkout metadata.
        manifest={k:sha256(v).hexdigest() for k,v in files.items() if k!='checkpoint.json'}
        assert sha256(json.dumps(manifest,sort_keys=True,separators=(',',':')).encode()).hexdigest()==FILES
    api,meta=load(None)
    folder=OUT/meta['session'][:12]
    folder.mkdir(exist_ok=True,parents=True)
    cfg=request()
    meter,env=measure()
    rollback(api,dict(cfg,florid=1,seed=71111))
    rows=[]
    for seed in SEEDS:
        for e in (0,)+AMOUNTS:
            row=pair(api,dict(cfg,florid=e,seed=seed),lambda a,c:check(a,c,meter,env))
            assert not row['trial']['foreign'] and not row['trial']['turns']
            assert row['trial']['chords']==['_']*5
            if not e: assert not row['added'] and not row['attempts']
            if seed==71111 or row['added']:
                print(seed,e,row['added'],[(x['thirdBelowBoth'],x['fifthBehind'],x['cycles'])
                                         for x in (row['control'],row['trial'])],flush=True)
            rows.append(row)
    bb=dict(cfg,key='Bb',text='Bb2*4 | '*5+'F3:7*4 | Bb2*4',closing='key',bpm=63,seed=73152)
    transfer=[pair(api,dict(bb,florid=e),capture) for e in (0,)+AMOUNTS]
    (folder/'native.json').write_text(json.dumps(dict(**meta,parent=CONTROL,control=identity['session'],
                                                  manifest=FILES,rows=rows,bb=transfer),
                                                  indent=1)+'\n')
    print('native',meta,'n',len(rows),'changed',sum(bool(r['added']) for r in rows),
          'assignments',sum(r['trial']['verified'] for r in rows),
          'proposed',sum(bool(r['attempts']) for r in rows),'Bb',[r['added'] for r in transfer])


if __name__ == '__main__':
    main()
