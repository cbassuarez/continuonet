"""A separate clock-only ablation on the *frozen* original offers.

.venv/bin/python -IB dev/practice/answer167_clock.py
No musical policy changes. Only a verified, matching A3 can supply its own
reread clock, and the only acceptable split is already in the frozen trial.
"""
from collections import Counter
from contextlib import contextmanager,nullcontext
from hashlib import sha256
import json
from pathlib import Path
import sys
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import answer167_check as panel
import answer167

ORIGINAL=panel.OUT
OUT=ORIGINAL/'clock33'


def load(file):
    return json.loads(file.read_bytes())


def save(path,data):
    with (OUT/path).open('x') as f:json.dump(data,f,indent=1,allow_nan=False)


def identity(q):
    return (q['i'],tuple(map(tuple,q['contacts'])),tuple(map(tuple,q['lifts'])))


def offers(log):
    return {identity(r) for r in log if r['status']=='proposed'}


def clock(p):
    return [int(row['mpb']) for row in p['trajectory']]


@contextmanager
def match_clock(prior,stats):
    import reader,play
    reader.verified24(prior)
    native=play.perform
    fixed=clock(prior)
    def matched(*a,**kw):
        # Existing planner reservations take priority. Their result still
        # has to match the verified clock on the final physical witness.
        if kw.get('clock33') is None:
            kw['clock33']=fixed[:]
            stats['supplied']+=1
        else:
            stats['reserved']+=1
        return native(*a,**kw)
    with reader._LOCK,patch.object(play,'perform',matched):
        yield


def run(api,cfg,reference=None,*,answer=False):
    import reader,play
    from r122 import speak122
    stats=Counter()
    reads=[]
    issued=[]
    log=[]
    native=api['_read']
    chains=reader.chains
    before=speak122.before
    original=play.perform
    def trace(*a,**kw):
        p=chains(*a,**kw)
        reader.verified24(p)
        issued.append(p)
        return p
    def part(c,section=False):
        final=len(reads)==4
        with match_clock(reference,stats) if reference is not None and final else nullcontext():
            raw=native(c,section=section)
        reads.append((c,json.loads(raw)))
        return raw
    with reader._LOCK,patch.dict(api,_read=part),patch.object(reader,'chains',trace),\
        answer167.policy(cfg,log) if answer else nullcontext():
        result=json.loads(api['realize'](json.dumps(cfg)))
    assert reader.chains is chains and speak122.before is before and play.perform is original
    if 'error' in result:return dict(error=result['error'],clock=dict(stats))
    assert result['sha256']==api['fingerprint']([result[k] for k in ('notes','bass','length')])
    assert len(issued)==len(reads)==5
    assert all(p['round024']['sha256']==r['sha256'] for p,(_,r) in zip(issued,reads,strict=True))
    final=issued[-1]
    assert len(final['round024']['variation106'])==1
    assert final['round024']['variation106'][0]['previous']==2
    return dict(result=result,clock=dict(stats),log=log,issued=final,reads=reads)


def strict_rows(before,after,origin,targets):
    # Compare all earlier rows too, including assignment and any transfer.
    def index(rows):
        d={(n['tick']-origin,n['pitch'],n['track']):n for n in rows}
        assert len(d)==len(rows)
        return d
    a,b=index(before),index(after)
    if not a.keys()<=b.keys():return 'lost or shifted contact'
    added=b.keys()-a.keys()
    if {(u,m,2) for u,m in targets}!=added:return 'unrelated attacks'
    consumed=set()
    for key,old in a.items():
        new=b[key]
        if old==new:continue
        start,m,track=key
        if track!=2:return 'changed lower hand'
        if 'transfer' in old or new!=dict(old,end=new['end']):return 'changed assignment'
        candidate=next(((at,pitch) for (at,pitch),lift in targets.items()
            if m==pitch and start<lift<at and lift==new['end']-origin),None)
        if not candidate:return 'unrelated release'
        t,m=candidate
        if b[t,m,2]!=dict(old,tick=t+origin):return 'new finger or end'
        consumed.add(candidate)
    if consumed!=set(targets):return 'release mismatch'


def assess(base,twin,trial,approved):
    if 'error' in twin or 'error' in trial:return dict(status='declined',reason=twin.get('error') or trial.get('error'))
    p=base['issued']
    a=base['result']
    q=trial['issued']
    b=trial['result']
    changes=offers(trial['log'])
    row=dict(clockTrial=trial['clock'],clockSelf=twin['clock'],sameSelf=twin['result']==a,
             sameFirstFour=base['reads'][:4]==trial['reads'][:4]==twin['reads'][:4],
             sameInput=base['reads'][4][0]==trial['reads'][4][0]==twin['reads'][4][0],
             sameTempo=clock(p)==clock(q),sameSchedule=a['sha256']==b['sha256'],
             retainedOffers=sorted(changes&approved),unexpectedOffers=sorted(changes-approved))
    if not all(row[k] for k in ('sameSelf','sameFirstFour','sameInput','sameTempo')):
        return dict(row,status='control or clock changed')
    if row['unexpectedOffers']:return dict(row,status='different proposal')
    if row['sameSchedule']:return dict(row,status='unchanged')
    if len(changes)!=1:return dict(row,status='ambiguous')
    i,contacts,lifts=next(iter(changes))
    if any(m!=n for (t,m),(u,n)in zip(contacts,lifts,strict=True)):return dict(row,status='unpaired')
    targets={tuple(x):lift for x,(lift,_)in zip(contacts,lifts,strict=True)}
    if any(p.get(k)!=q.get(k) for k in ('seed','instrument','registration','bass','structure','meter','key','expanded')):
        return dict(row,status='score or plan')
    if a['length']!=b['length'] or a['bass']!=b['bass']:return dict(row,status='bass timing')
    y,z=(r['join29']['after']['body'] for r in (a,b))
    if y['starts']!=z['starts'] or y['physical']['tempo']!=z['physical']['tempo'] or y['physical']['cut']!=z['physical']['cut']:
        return dict(row,status='physical clock')
    for field,h,k,start in [('reader',p['fingering']['assignments'],q['fingering']['assignments'],0),
            ('issued',y['physical']['rows'],z['physical']['rows'],y['starts'][-1])]:
        issue=strict_rows(h,k,start,targets)
        if issue:return dict(row,status='spill',where=field,reason=issue)
    return dict(row,status='clean',slot=i,control=a['sha256'],trial=b['sha256'])


def main():
    assert __debug__
    frozen=load(ORIGINAL/'plan.json')
    for path,digest in frozen['scriptHashes'].items():
        assert sha256((HERE/path).read_bytes()).hexdigest()==digest
    assert sha256((ORIGINAL/'summary.json').read_bytes()).hexdigest()=='5dde383ae0cb8da0af7c573821edc8d04aba873b8ef22b5c853dd9e1487b2c16'
    api,meta=panel.setup()
    assert meta['files']['bridge.py']==frozen['meta']['files']['bridge.py']
    OUT.mkdir(exist_ok=True)
    rows=[]
    for name in panel.CASES:
        for seed in panel.SEEDS:
            study=load(ORIGINAL/f'{name}-{seed}.json')
            cfg=study['config']
            assert cfg==panel.case(name,seed)
            approved=offers(study['trial']['log'])
            if not approved:
                assert study['comparison']['result']=='same'
                rows.append(dict(name=name,seed=seed,status='no original proposal'))
                continue
            base=run(api,cfg)
            assert base['result']['sha256']==study['control']['schedule']
            assert base['reads'][-1][0]['continuation']['after']['digest']==study['control']['prior']
            twin=run(api,cfg,base['issued'])
            trial=run(api,cfg,base['issued'],answer=True)
            row=assess(base,twin,trial,approved)
            if row['status']=='clean':
                replay=run(api,cfg,base['issued'],answer=True)
                if replay.get('result')!=trial['result'] or replay['reads']!=trial['reads']:
                    row['status']='native replay differs'
                else:
                    row['nativeReplay']=True
                    save(f'{name}-{seed}.json',dict(config=cfg,control=base['result'],trial=trial['result'],
                        split=row,matched=clock(base['issued'])))
            rows.append(dict(name=name,seed=seed,**row))
            print(name,seed,row,flush=True)
    save('summary.json',dict(rows=rows))
    print(Counter(r['status'] for r in rows))


if __name__=='__main__':
    main()
