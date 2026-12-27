"""Recheck all fresh R042 scores. A changed decision needs a physical witness for every join."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import sys,json,time
D=Path(__file__).resolve().parent
L=D.parents[1]/'local/round043'
sys.path[:0]=[str(D.parent),str(D.parent/'round042')]
from round042.runner import cases,init
from round042.probe import L as prev
from round024.takes import reading

def report(task):
    import keyaudit,substitution15,reader
    from r029 import join29
    from r024.ledger24 import fingerprint
    (i,cfg),old=task
    assert old['seed']==cfg['seed']
    start=time.perf_counter()
    p=reader.chains(**cfg)
    raw=reader.verified24(p)
    notes,tempo,ppq=keyaudit.decode(raw)
    t=p['round024']
    hands=p['fingering']['assignments']
    assert keyaudit.scan(notes,tempo,ppq)['passed'] and substitution15.verify(notes,tempo,ppq,hands)
    required=join29.sevenths(p,None)
    faults=[]
    for slot,r in required.items():
        try:join29.complete(p,{slot:r},hands)
        except ValueError as ex:faults.append([slot,str(ex)])
    if required:
        assert len(required)==2 and i in (1,2)
    log=t.get('rehearsal43')
    changed=t['sha256']!=old['sha']
    assert not changed or any(old['approaches']) and log and log['reference']==old['sha']
    if changed:
        assert not faults
    row=dict(seed=cfg['seed'],line=i,instrument=p['instrument'],changed=changed,log=log,
             source=old['sha'],digest=t['sha256'],hands=fingerprint(hands),n=len(notes),
             elapsed=round(time.perf_counter()-start,3),count=len(required),faults=faults,
             prior=sum(bool(x) for x in old['approaches']))
    if any(old['approaches']):
        # Reproduce the earlier untreated path via the original sealed player in a separate process.
        tag=L/('case-'+str(cfg['seed'])+'-'+t['model'])
        tag.with_suffix('.mid').write_bytes(raw)
        tag.with_suffix('.json').write_text(json.dumps(dict(take=dict(reading(p),rounds=cfg['passes']),
              settings=cfg,structure=p['structure'],tempo=tempo,notes=notes,registration=p['registration'],
              positions=t['details']['approaches'],fingers=hands),default=lambda v:v.item()))
    return row

def capture(player):
    jobs=list(zip(cases(),map(json.loads,(prev/'full.jsonl').read_text().splitlines()),strict=True))
    if player.parent.name=='round042':
        jobs=[j for j in jobs if any(j[1]['approaches'])]
    jobs.sort(key=lambda j:not any(j[1]['approaches']))
    with ProcessPoolExecutor(max_workers=2,initializer=init,initargs=(player,)) as pool:
        with (L/(player.name+'.jsonl')).open('w') as out:
            for r in pool.map(report,jobs):
                print(json.dumps(r),file=out,flush=True)

def summarize(player):
    rows=list(map(json.loads,(L/(player.name+'.jsonl')).read_text().splitlines()))
    assert len(rows)==288
    old=list(map(json.loads,(L/'player-9dbbd899f0ff.jsonl').read_text().splitlines()))
    detail=[]
    for r in rows:
        if not r['prior']:continue
        o,=[z for z in old if r['seed']==z['seed']]
        assert o['digest']==r['source']
        a,b=[json.loads((L/('case-'+str(r['seed'])+'-R0'+k+'.json')).read_bytes()) for k in ('42','43')]
        assert a['registration']==b['registration']
        before=next(x['start'] for x in a['positions'] if x['faults'])
        def select(x,test):return [n for n in x['fingers'] if test(n)]
        def fixed(test):return select(a,test)==select(b,test)
        def pitches(x):return [(n[2],n[3]) for n in x['notes'] if n[3]!=2]
        assert pitches(a)==pitches(b)
        first=min([q['tick'] for q in a['fingers'] if q not in b['fingers']]+[q['tick'] for q in b['fingers'] if q not in a['fingers']] or [before])
        def attacks(x):return len(select(x,lambda n:n['track']==2))
        def trace(t):return [n['degree'] for n in t['positions']]
        assert trace(a)==trace(b)
        data=dict(r,earlier=fixed(lambda n:n['tick']<before),first=first,cut=before,
                  lower=fixed(lambda n:n['track']!=2),clock=a['tempo']==b['tempo'],degree=trace(a),
                  upper=[attacks(a),attacks(b)],upper_delta=attacks(b)-attacks(a))
        detail.append(data)
    ledger=[(z['seed'],z['digest'],z['hands']) for z in rows]
    summary=dict(checkpoint=player.name,archive=sha256(player.with_suffix('.zip').read_bytes()).hexdigest(),
        requests=len(rows),changed=sum(r['changed'] for r in rows),sevenths=sum(r['count'] for r in rows),
        misses=[sum(r['prior'] for r in rows),sum(len(r['faults']) for r in rows)],
        before_target=sum(r['earlier'] for r in detail),lower=sum(r['lower'] for r in detail),
        clock=sum(r['clock'] for r in detail),delta=sum(r['upper_delta'] for r in detail),
        modes=Counter(r['log']['mode'] for r in detail),ledger=sha256(json.dumps(ledger).encode()).hexdigest())
    print(summary)
    (D/'compare.json').write_text(json.dumps(dict(summary=summary,cases=detail),indent=1)+'\n')

if __name__=='__main__':
    path=Path(sys.argv[1]).resolve()
    if len(sys.argv)>2:summarize(path)
    else:capture(path)
