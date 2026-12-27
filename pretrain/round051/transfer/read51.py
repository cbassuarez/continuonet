"""Measure ordinary whole readings and genuine stream cuts. No interventions or retries."""
from pathlib import Path
import sys,json,traceback
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
from design import HERE,PRE,OUT,LOCAL,BASE
sys.path.insert(0,str(PRE/'round042/transfer'))
from run import check,sha,encode,fp,init,keys,full,ProcessPoolExecutor
LOCK='734e6ff5cde7f8b10b7a8e96e21cc40263d948c778a34caa4c9ef05e3b921304'
ARCHIVE='e6a92a90f964bddeca40fd9a7005a5454688708e02c7f2b83783f4bd3ef4d691'


def jobs():
    assert sys.dont_write_bytecode and __debug__
    d=json.loads(check(HERE/'frozen.json',LOCK))
    check(HERE/'design.py',d['method'])
    check(HERE/'PLAN.md',d['plan'])
    return json.loads(check(HERE/'panel.json',d['panel']))


def read(cfg,n,mode,past):
    import reader,keyaudit,substitution15,mr09
    from r024.ledger24 import fingerprint
    from r029.contact import contact29
    from r029 import join29
    from r042 import memory42
    from r025.returns import echo25
    keep=n if mode=='lead' else None
    kwargs={} if mode=='whole' else dict(continuation=dict(keep=keep,after=past))
    expected=fp([kwargs,cfg])
    observations=[]
    # Observe the native entry opportunities before the minimum history length
    # filter. Keep references to the actual log rows, including any aborted solve.
    real=memory42.gate
    def observe(player,i,logits,noise):
        if i and player.pool20:
            e=player.env
            s=e.sl[i]
            j=s.event
            if (j>0 and (keep is None or j<keep) and j<e.n*e.cycles and len(e.parts[j])==1
                    and s.d in echo25._LENGTHS and echo25._free(player,i)):
                observations.append((j,player.log[-1],(logits+noise).tolist()))
        return real(player,i,logits,noise)
    try:
        with patch.object(memory42,'gate',observe):
            p=reader.chains(**cfg,**kwargs)
    except reader.NoReading as exc:return dict(status='declined',reason=str(exc)[:1200]),None
    except ValueError as exc:return dict(status='refused',reason=str(exc)[:1200]),None
    finally:assert fp([kwargs,cfg])==expected
    assert p['seed']==cfg['seed'] and p['instrument']==cfg['instrument']
    raw=reader.verified24(p)
    data=keyaudit.decode(raw)
    notes,tempo,ppq=data
    rows=p['fingering']['assignments']
    assert ppq==960 and keyaudit.scan(*data)['passed'] and substitution15.verify(*data,rows)
    assert mr09.verify(p,data)==p['mr09']['joined'] and keys(rows)==notes
    assert notes==sorted((round(a['on']*960),round(a['end']*960),a['m'],0 if a['bass'] else
                    2 if a['hand']=='R' else 1) for a in p['actions'])
    tr=p['round024']
    assert tr['sha256']==sha(raw)
    log=tr.get('join29')
    if log:
        after=log['after']
        body=after['body']
        physical=body['physical']
        assert body['closed']==(mode!='lead') and body['stages']==(2 if past else 1)
        assert log['before']==(past or {}).get('digest') and fingerprint(body)==after['digest']
        assert log['source']==sha(raw) and log['keep']==keep
        assert log['resolved']==(past['body']['owed'] if past else [])
        assert contact29._valid(physical)
        inc,last,owed=join29.portion(p,raw,keep)
        assert body['owed']==owed and body['starts'][-1]==0
        assert inc['cut']==physical['cut'] and keys(inc['rows'])==keys(physical['rows'])
        assert [list(e) for e in inc['tempo']]==[list(e) for e in physical['tempo']]
        for rank,pitch in log['resolved']:
            assert p['structure'][0]['voicing'][rank]==pitch
            assert any(r['tick']==0 and r['pitch']==pitch and r['track']==2 for r in physical['rows'])
        if past:assert join29.exact(past['body'],join29.previous(join29.score(p['structure'][0])),p['structure'][0]['voicing'])
        timing={k:log.get(k) for k in ('before','mode','edits','resolved','pause_ms','refusals','keep')}
        timing.update(digest=after['digest'],owed=owed,history=body['history30'])
    else:
        assert mode=='whole'
        physical=dict(rows=rows,tempo=tempo,cut=round(p['length']*960))
        after=None
        timing={'pause_ms':0}
    required=join29.sevenths(p,keep)
    def ok(i):
        try:join29.complete(p,{i:required[i]},physical['rows'])
        except (AssertionError,ValueError) as e:return str(e) or type(e).__name__
        return True
    try:
        if mode=='whole':
            test=join29.judge(p,{},None,None)
            assert test['pause_ms']==test['edits']==0 and test['after']['body']['physical']['rows']==rows
        judge='accepted'
    except (AssertionError,ValueError) as e:judge=str(e) or type(e).__name__
    seen=memory42.observations(p,data)
    # Retained opportunities must match an actual row in the returned plan.
    matched={}
    for i,r,draw in observations:
        v=p['voicelines'][i]
        if r is v or encode(r)==encode(v):matched[i]=draw
    lines=[{k:v for k,v in r.items() if k in ('slot','action','entry14','prior','rank','keys','strikes') or 'draw' in k}
           for r in p['voicelines']]
    assert reader.verified24(p)==raw
    return dict(status='played',midi=sha(raw),mode=mode,source_fingers=fp(rows),seed=p['seed'],by_join={i:ok(i) for i in required},
         registration=p['registration'],structure=p['structure'],cadences=p['cadential']['cadences'],timing=timing,judge=judge,
         omit=tr['omit'],lines=lines,seen=seen,observed=matched,protected=sorted(memory42.protected(p)),physical=physical,
         memory={k:v for k,v in tr.items() if 'memory' in k or '51' in k},
         motions=tr['details']['approaches'],counterpoint={k:p['counterpoint'][k] for k in ('unprepared','parallels')}),json.loads(encode(after))


def attempt(pair):
    idx,c=pair
    stages=[]
    prior=allkeys=None
    try:
        for i,cfg in enumerate(c['jobs']):
            mode='whole' if c['route']=='whole' else ('lead' if i==0 else 'return')
            arm,prior=read(cfg,c['width'],mode,prior)
            stages.append(arm)
            if arm['status']!='played':break
            allkeys=full(allkeys,arm['physical'],arm['timing']['pause_ms'])
            arm['timeline']=fp(allkeys)
    except Exception:return dict(index=idx,stages=stages,error=traceback.format_exc())
    return dict(index=idx,stages=stages)


def main():
    f=BASE if len(sys.argv)==1 else LOCAL/sys.argv[1]
    pin=ARCHIVE if f==BASE else sys.argv[2]
    check(f.with_suffix('.zip'),pin)
    rows=[]
    OUT.mkdir(exist_ok=True,parents=True)
    with ProcessPoolExecutor(max_workers=2,initializer=init,initargs=(f,)) as pool:
        for i,r in enumerate(pool.map(attempt,enumerate(jobs()))):
            if 'error' in r and (i<5 or not any('error' in x for x in rows)):print(r['error'][-750:],flush=True)
            rows.append(r)
            if (i+1)%12==0:print(i+1,sum('error' in x for x in rows),flush=True)
    blob=encode(dict(archive=pin,plan=LOCK,method=sha(Path(__file__).read_bytes()),rows=rows))
    path=OUT/(f.name+'.json')
    if path.exists():assert path.read_bytes()==blob
    else:path.write_bytes(blob)
    print(sha(blob))


if __name__=='__main__':main()
