"""Exercise the public restore request against all frozen R036 schedules and route probes."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import json
import os
import sys
import traceback

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LOCAL = ROOT / 'local/round038/restore'
TRANSFER = HERE.parent / 'transfer'
sys.path.insert(0, str(TRANSFER))
from study import init, checked, encode, fingerprint, digest, source, inspect
from summarize import observations

CANDIDATE = ROOT / 'local/round038/player-16c2763d2d43'
PINS = {
    'local/round038/transfer/observations.json': 'cb394c12595588bad926d89f9aed65bf8bd461766565f8f7c4db4235d445b50a',
    'local/round038/transfer/predictions.json': '2d67be653241d4e6bd5b3a300421ab9975decbeb5dd67d2176a19e66277d33e2',
}
BASE = {'spread','place','resolution'}


def keyed(p):
    a = p['fingering']['assignments']
    d = {(r['tick'],r['end'],r['pitch'],r['track']):r for r in a}
    assert len(d)==len(a)
    return d


def gesture(actions, slot):
    return sorted((round(n['on']*960), round(n['end']*960), n['m'], n['kind'])
                  for n in actions if n['hand']=='R' and n['i']==slot and n['kind'] not in BASE)


def run(job, old, sites):
    import reader
    from r028 import ground28
    from r038 import answer38
    from r024.physical.physical24 import analyze
    from instrument import render
    capture={}
    plan=ground28.plan
    choose=answer38.choose
    # Observe the first solve before reservation, and the ordinary performance just
    # before any answer. Both wrappers call through exactly once with original args.
    def before(base,*args,**kw):
        assert 'initial' not in capture
        capture['initial']=[dict(n) for n in base['actions']]
        capture['source']=base['round022']['sha256']
        return plan(base,*args,**kw)
    def after(p,*args,**kw):
        assert 'plain' not in capture
        capture['plain']=p
        return choose(p,*args,**kw)
    with patch.object(ground28,'plan',before),patch.object(answer38,'choose',after):
        q=reader.chains(**job['cfg'],answer='restore')
    p=capture['plain']
    base=capture['initial']
    log=q['round024']['answer38']
    audit=q['round024'].get('ground28',{})
    assert q['round024']['model']=='R038' and log['requested']=='restore' and log['rank']=='byte'
    assert audit.get('source')==capture['source']
    data,final=reader.verified38(p),reader.verified38(q)
    raw,actual=source(p,data),source(q,final)
    assert old['midi']==log['reference']==digest(data)
    assert old['fingers']==fingerprint(p['fingering']['assignments'])
    assert log['sha256']==digest(final)
    assert old['clock']==fingerprint(actual[1]) and raw[1:]==actual[1:]
    assert old['structure']==fingerprint(q['structure'])
    assert old['registration']==fingerprint(q['registration'])
    assert old['omit']==list(q['round024']['omit'])
    assert old['left']==fingerprint([r for r in q['fingering']['assignments'] if r['track']!=2])
    for k in ('seed','registration','instrument','bass','structure','counterpoint'):
        assert q[k]==p[k], k
    assert q['temperament']==render.tuning(n['m'] for n in q['actions'])
    slots={s['slot']:s for s in old['slots']}
    assert all(all(slots[r['slot']][k]==v for k,v in r.items()) for r in inspect(job,p,raw))
    faults={r['slot']+1:r['issues'] for r in audit.get('faults',())}
    assert set(faults)<=slots.keys()
    candidates=[]
    rows=[]
    for i,r in slots.items():
        prior=gesture(base,i)
        regular=gesture(p['actions'],i)
        revised=gesture(q['actions'],i)
        eligible=bool(i in faults and prior and i-1 in audit.get('held',()))
        if eligible:
            candidates.append(dict(slot=i,kinds=sorted({v[3] for v in prior})))
        routes=[a for a in r.get('attempts',()) if a.get('adjacent')]
        predicted=sites.get(i)
        assert bool(routes)==bool(predicted and predicted['chosen'])
        rows.append(dict(slot=i,clause=r['clause'],faults=faults.get(i,[]),prior=prior,plain=regular,
                         after=revised,tag=eligible,viable=bool(routes),screen=r.get('declined'),
                         attempted=len(r.get('attempts',[])),errors=r['errors']))
    assert candidates==audit.get('displaced',[])
    wanted=[r['slot'] for r in rows if r['tag'] and r['viable']]
    expected=wanted[0] if wanted else None
    assert log.get('slot')==expected, (log,wanted)
    assert log['status']==('played' if wanted else 'declined')
    calls=[]
    for c in candidates:
        i=c['slot']
        if i in sites:
            calls.extend([i]*sites[i]['calls'])
        if i==expected:break
    assert calls==[a['slot'] for a in log['attempts']]
    assert all(a['slot'] in [x['slot'] for x in candidates] for a in log['screen'])
    result=dict(index=old['index'],design=old['design'],degree=old['degree'],instrument=old['instrument'],
                clean=old['clean'],repair=audit['selected'],slots=rows,wanted=wanted,played=expected,
                calls=calls,ordinary=old['midi'],midi=digest(final),source=capture['source'])
    for item in rows:
        if item['slot']!=expected:
            assert item['after']==item['plain']
    if not wanted:
        assert data==final and p['actions']==q['actions']
        assert old['fingers']==fingerprint(q['fingering']['assignments'])
        return result
    i=expected
    goal=sites[i]
    route,=[a for a in slots[i]['attempts'] if [a['role'],a['sign']]==goal['chosen']]
    assert route['adjacent'] and [log['route']['role'],log['route']['direction']]==goal['chosen']
    assert route['midi']==goal['midi']==digest(final)!=old['midi']
    assert route['assignments']==fingerprint(q['fingering']['assignments'])
    assert all(not r['errors'] for r in inspect(job,q,actual))
    assert not analyze(q,actual)['summary']['unresolved_exact']
    assert not q['counterpoint']['unprepared'] and not q['counterpoint']['parallels']
    orig,now=keyed(p),keyed(q)
    host,=orig.keys()-now.keys()
    extra=sorted(now.keys()-orig.keys())
    assert all(orig[k]==now[k] for k in orig.keys() & now.keys())
    assert [list(n[:3]) for n in extra]==route['notes'] and all(n[-1]==2 for n in extra)
    assert (extra[0][0],extra[-1][1],extra[0][2],2)==host and extra[-1][2]==host[2]
    f,h=route['fingers']
    assert h-f==route['sign'] and orig[host]['finger']==f
    assert [now[k]['finger'] for k in extra]==[f,h,f]
    assert all('transfer' not in a for a in [orig[host],*[now[k] for k in extra]])
    voice='v'+str(q['structure'][i]['voicing'].index(host[2]))
    contact=[a for a in reader.performance(q)['contacts']
             if (a['start'],a['stop'],a['pitch'],a['track']) in extra]
    assert len(contact)==3 and all(a['line']['voices']==[voice] for a in contact)
    item,=[r for r in rows if r['slot']==i]
    assert not item['plain'] and len(item['after'])==3
    assert [tuple(n[:3]) for n in item['after']]==[n[:3] for n in extra]
    return dict(result,route=goal['chosen'],voice=voice,
                same_notes=[n[:3] for n in item['prior']]==[n[:3] for n in item['after']],
                same_keys=[n[2] for n in item['prior']]==[n[2] for n in item['after']])


def trial(payload):
    try:return run(*payload)
    except Exception:return dict(index=payload[1]['index'],error=traceback.format_exc())


def main():
    player=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else CANDIDATE
    for name,h in PINS.items(): checked(ROOT/name,h)
    tasks,rows,pins=observations()
    assert all('midi' in row for row in rows)
    decisions=json.loads((LOCAL.parent/'transfer/predictions.json').read_bytes())['decisions']
    pay=[(task,old,{v['slot']:v for v in decisions if v['index']==i}) for i,(task,old) in enumerate(zip(tasks,rows,strict=True))]
    out=[]
    with ProcessPoolExecutor(max_workers=2,initializer=init,initargs=(player,)) as pool:
        for i,r in enumerate(pool.map(trial,pay)):
            assert r['index']==i
            if 'error' in r and i<4:print(r,flush=True)
            out.append(r)
            if (i+1)%16==0: print('checked',i+1,'errors',sum('error' in x for x in out),flush=True)
    LOCAL.mkdir(parents=True,exist_ok=True)
    raw=encode(dict(pins=dict(PINS,archive=digest(player.with_suffix('.zip').read_bytes()),
                     study=pins['pretrain/round038/transfer/study.py'],panel=pins['pretrain/round038/transfer/panel.json'],
                     checks=digest(Path(__file__).read_bytes())),results=out))
    dest=LOCAL/(player.name+'.json')
    dest.write_bytes(raw)
    print(digest(raw))
    assert len(out)==96 and all('error' not in x for x in out)


if __name__=='__main__':main()
