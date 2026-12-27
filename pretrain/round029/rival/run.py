"""One arm per isolated process, using only the sealed reader and judge."""
from pathlib import Path
from hashlib import sha256
from time import perf_counter
import sys,os,json

sys.path.insert(0,str(Path(__file__).resolve().parent))
from pins import HERE,SEAL,OUT,PINS,check,digest,schedule,save
cases=check()
pin=HERE/'seeds.json'
assert digest(pin)=='963a7a8c4381b426d22da9ed8a98b0032106f3b0f92816e86ea953142051ebf6'
seeds=schedule(cases)
assert json.loads(pin.read_bytes())==dict(pins=PINS,plan=digest(HERE/'PLAN.md'),schedule=seeds)
os.chdir(SEAL)
sys.path.insert(0,str(SEAL))
import reader,keyaudit,substitution15
from r029 import join29 as j
from r029.contact import contact29 as c
from r024.ledger24 import fingerprint
assert j.contact29.solve is c.solve


def append(old,phys,pause):
    rows=old['rows'].copy() if old else []
    tempo=old['tempo'].copy() if old else []
    end=old['cut'] if old else 0
    start=end+pause
    if pause:
        tempo.append((end,960000))
    tempo.extend((t+start,u) for t,u in phys['tempo'])
    for note in phys['rows']:
        r=dict(note,tick=note['tick']+start,end=note['end']+start)
        if 'transfer' in r:
            t=r['transfer']
            r['transfer']=dict(t,start=t['start']+start,end=t['end']+start)
        rows.append(r)
    cut=phys['cut']+start
    notes=[(r['tick'],r['end'],r['pitch'],r['track']) for r in rows]
    assert keyaudit.scan(notes,tempo,960)['passed']
    assert substitution15.verify(notes,tempo,960,rows)
    clock=keyaudit.clock(tempo)
    local=keyaudit.clock(phys['tempo'])
    assert clock(start)-clock(end)==pause*j.MS
    for n in phys['rows']:
        for mark in ('tick','end'):
            assert clock(n[mark]+start)-clock(start)==local(n[mark])
    if old:
        assert old['rows']==rows[:len(old['rows'])]
        gap=(clock(start+min(n['tick'] for n in phys['rows']))-clock(max(n['end'] for n in old['rows'])))/j.MS
        assert gap>=pause
    else:
        gap=None
    return dict(rows=rows,tempo=tempo,cut=cut),gap


def check_music(p,keep,raw):
    required=j.sevenths(p,keep)
    arrivals=[x['degree'] for i,x in sorted(required.items())]
    try:
        seg,last,due=j.portion(p,raw,keep)
    except ValueError:
        return dict(arrivals=arrivals,complete=None),None
    try:
        j.complete(p,required,seg['rows'])
        good=True
    except ValueError:
        good=False
    return dict(arrivals=arrivals,complete=good), (seg,last,due)


def audit(p,req,prev,whole,log):
    raw=reader.verified29(p)
    keep=req['keep']
    record,portion=check_music(p,keep,raw)
    record.update(sha=sha256(raw).hexdigest(),left=fingerprint([n for n in p['actions'] if n['hand']=='L']),
                  tempo=fingerprint([r['mpb'] for r in p['trajectory']]))
    if not log:
        return record,whole
    assert record['complete'] is True
    seg,last,due=portion
    after=log['after']
    assert after['digest']==fingerprint(after['body'])
    body=after['body']
    assert body['last']==last and body['owed']==due
    assert body['closed']==(keep is None)
    assert log['before']==(req['after']['digest'] if prev else None)
    assert log['resolved']==(prev['owed'] if prev else [])
    if prev:
        arrival=j.score(p['structure'][0])
        assert j.exact(prev,j.previous(arrival),arrival['grip'])
        assert all(any(n['pitch']==m and n['track']==2 and n['tick']==0
                       for n in seg['rows']) for rank,m in prev['owed'])
    signature=lambda part:sorted((n['tick'],n['end'],n['pitch'],n['track']) for n in part['rows'])
    phys=body['physical']
    assert phys['cut']==seg['cut'] and phys['tempo']==[list(t) for t in seg['tempo']]
    assert signature(phys)==signature(seg)
    full,gap=append(whole,phys,log['pause_ms'])
    record.update(wait=log['pause_ms'],gap=gap,edits=log['edits'],resolved=len(log['resolved']),
        owed=len(due),state=after['digest'],full=fingerprint(full),retained=len(phys['rows']))
    return record,full


def attempt(arm,job,token,keep,whole):
    req=dict(after=token,keep=keep)
    record=dict(seed=job['seed'],proposals=1)
    p=log=None
    start=perf_counter()
    try:
        if arm=='rival':
            prev=j.state_of(token)
            p=reader.chains(**job)
            log=j.judge(p,req,prev,projection=None)
        else:
            p=reader.chains(**job,continuation=req)
            log=p['round024']['join29']
    except (ValueError,AssertionError) as err:
        record['reason']=str(err)[:240]
        if arm=='planner' and isinstance(err,reader.NoReading) and len(err.args)>1:
            for result in err.args[1]:
                if isinstance(result,dict) and result.get('stage')=='continued hand':
                    record['refusals']=result['attempts']
                    record['proposals']=len(result['attempts'])
    record['elapsed']=perf_counter()-start
    if p is not None:
        assert p['seed']==job['seed']
        assert ('join29' in p['round024'])==(arm=='planner')
        prev=j.state_of(token)
        obs,whole=audit(p,req,prev,whole,log)
        record.update(obs)
    if log is not None:
        if arm=='planner':
            record.update(proposals=1+len(log['refusals'])+bool(log.get('support')),
                          mode=log['mode'],support=bool(log.get('support')),refusals=log['refusals'],
                          original=log['original'])
        token=log['after']
    record['accepted']=log is not None
    return record,token,whole


def chain(i,case,arm):
    token=whole=None
    jobs=[]
    for n,job in enumerate(case['jobs']):
        keep=case['width'] if n<2 else None
        options=seeds[i][n]
        attempts=[]
        jobs.append(attempts)
        for seed in options if arm=='rival' else options[:1]:
            before=fingerprint(token)
            row,after,whole=attempt(arm,dict(job,seed=seed),token,keep,whole)
            assert before==fingerprint(token)
            attempts.append(row)
            if row['accepted']:
                token=after
                break
            assert after==token
        else:
            break
    return dict(index=i,name=case['name'],instrument=job['instrument'],school=job['school'],jobs=jobs)


if __name__=='__main__':
    arm=sys.argv[1]
    assert arm in ('rival','planner')
    OUT.mkdir(parents=True,exist_ok=True)
    rows=[]
    for i,case in enumerate(cases):
        row=chain(i,case,arm)
        rows.append(row)
        print(arm,i,[(len(jobs),jobs[-1].get('wait',jobs[-1].get('reason'))) for jobs in row['jobs']],flush=True)
    save(OUT/(arm+'.json'),dict(seal=PINS,seeds=digest(pin),arm=arm,rows=rows))
