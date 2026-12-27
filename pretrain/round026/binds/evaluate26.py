"""Compare one offered gesture with the exact realized R025 in the same job."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from itertools import permutations
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from panel26 import freeze
from trace26 import (HERE,OUT,save,digest,reader,arrival24,legacy06,ledger24,keyaudit,anticipate25,
                     keybed,voice15,voice11,play,substitution15)
import binds26
import fingers15


def state():
    return keybed.Bed.commit,voice15.Player.finger,voice15.Player.prepare,voice11.Player.ending,play.perform


def ablate(base,packet,respond):
    row=binds26.opportunity(base)
    pinned=anticipate25.commitments(base,row['start'])
    out={}
    for feature,value in (('delay',None),('replay_orders',{}),('carried',())):
        try:
            with patch.object(binds26,feature,lambda *args:value),arrival24.retained(base,row),binds26.schedule(base,row,pinned):
                p=arrival24.handle(packet,respond)
            # Require the same geometry, releases and earlier actions even in ablation.
            binds26.check(base,p,row,pinned,packet['config']['rh_options']['omit'])
            out[feature]='ok'
        except (ValueError,AssertionError,legacy06.Rejected) as exc:
            out[feature]=str(exc)[:160]
    return out


def adversarial(base,packet,respond,proposal):
    row=binds26.opportunity(base)
    pinned=anticipate25.commitments(base,row['start'])
    hooks=state()
    def cancel(*args):
        assert state()!=hooks
        raise KeyboardInterrupt()
    with patch.object(arrival24,'handle',cancel):
        try:
            binds26.plan(base,packet,respond)
        except KeyboardInterrupt:
            assert state()==hooks
        else:
            raise AssertionError('Unreported interruption')
    def decline(*args):
        raise ValueError('Synthetic proposal refusal')
    with patch.object(arrival24,'handle',decline):
        assert binds26.plan(base,packet,respond) is base
        assert state()==hooks
    changed=deepcopy(base)
    prior=anticipate25.commitments(changed,row['start'])
    exchange=next((v for v in prior.values() if 'transfer'in v and v['track']==2),None)
    if exchange:
        exchange['transfer']['end']+=1
    else:
        next(n for n in prior.values() if n['track']==2)['end']+=1
    try:
        binds26.check(changed,deepcopy(proposal),row,prior,packet['config']['rh_options']['omit'])
    except ValueError as exc:
        assert str(exc) in ('Changed a committed contact or transfer','Earlier fingers required')
        return 'transfer' if exchange else 'end'
    raise AssertionError('Accepted a modified prior commitment')


def earliest(base,p,row):
    # Exhaustive independent short-horizon replay, using fingers15.verify only.
    moved=p['round022']['binds26']['shifted']
    if not moved:
        return
    ticks,={b-a for m,a,b in moved}
    delay={(m,b) for m,a,b in moved}
    pre=sorted((n for n in base['fingering']['assignments'] if n['track']==2 and n['tick']<row['start']),
               key=lambda n:n['tick'])
    assert not any('transfer'in n for n in pre)
    new=[n for n in p['fingering']['assignments'] if n['track']==2 and row['start']<=n['tick']<row['join']]
    assert len(new)==3
    raw,tempo,q=keyaudit.decode(legacy06.encode(p))
    time=keyaudit.clock(tempo)
    assert max(time(n['tick'])-time(row['start']) for n in new)<60*1000*q
    found=[]
    for offset in range(ticks+1):
        onset=[dict(n,tick=n['tick']-(ticks-offset if (n['pitch'],n['tick']) in delay else 0)) for n in new]
        notes=[(n['tick'],n['end'],n['pitch'],2) for n in pre+onset]
        valid=[]
        for choice in permutations(range(1,6),3):
            witness=pre+[dict(n,finger=k) for n,k in zip(onset,choice,strict=True)]
            if fingers15.verify(notes,tempo,q,witness):
                valid.append(choice)
        if valid:
            found.append((offset,len(valid)))
    assert len(found)==1 and found[0][0]==ticks
    return dict(first_ticks=ticks,assignments=found[0][1],examined=60*(ticks+1),
                ms=round((time(row['start']+ticks)-time(row['start']))/(1000*q),6))


def locked(p,cut):
    return ([n for n in p['actions'] if n['hand']!='R' or round(960*n['on'])<cut],
            [n for n in p['fingering']['assignments'] if n['track']!=2 or n['tick']<cut])


def audit(base,p,row):
    raw=legacy06.encode(base)
    dec=legacy06.encode(p)
    assert raw!=dec
    assert p['round022']['sha256']==sha256(dec).hexdigest()
    before,tempo,q=keyaudit.decode(raw)
    after,clock,res=keyaudit.decode(dec)
    assert tempo==clock and q==res==960
    cut=row['start']
    def keep(rows):
        return [n for n in rows if n[0]<cut or n[-1]!=2]
    assert keep(before)==keep(after)
    assert locked(base,cut)==locked(p,cut)
    assert base['structure'][:-1]==p['structure'][:-1]
    for k in ['registration','key','expanded','meter','bass','seed','instrument','time_signature']:
        assert base[k]==p[k]
    assert base['counterpoint']['required_motion']==p['counterpoint']['required_motion']
    assert not p['counterpoint']['unprepared'] and not p['counterpoint']['parallels']
    assert substitution15.verify(after,tempo,q,p['fingering']['assignments'])
    for data in (raw,dec):
        (OUT/(sha256(data).hexdigest()+'.mid')).write_bytes(data)
    hold=lambda notes:[(a,b,k) for a,b,k,h in notes if h==2 and a<row['join']<b and k%12==row['local_pc']]
    assert not hold(before) and hold(after)
    entry,arrival=p['structure'][-2:]
    assert entry['b']==arrival['b']+1 and arrival['b']%12==row['local_pc']
    assert sorted(((m-arrival['b'])%12,z-m) for m,z in zip(entry['voicing'],arrival['voicing'],strict=True))==[
        (0,0),(5,-1 if row['degree']=='V' else -2),(10,-3)]
    assert not any(r['faults'] for r in p['round022']['details']['approaches'])
    a,b,m=hold(after)[0]
    time=keyaudit.clock(tempo)
    return dict(contacts=len(keep(before)),exchanges=sum('transfer'in n for n in locked(p,cut)[1]),
                held=[a,b,m],join=row['join'],join_s=round(time(row['join'])/(1.e6*q),6),
                removed=len(set(before)-set(after)),added=len(set(after)-set(before)),
                feedback=all(x['feedback']==y['feedback'] for x,y in zip(
                    base['trajectory'][:row['event']-1],p['trajectory'][:row['event']-1],strict=True)))


def evaluate(group,spec):
    cfg=spec['cfg']
    record={k:spec[k] for k in ('name','mode','group','degree')}
    record.update(seed=cfg['seed'],instrument=cfg.get('instrument','harpsichord'))
    old=anticipate25.plan
    hooks=state()
    def run(base,packet,respond):
        base=old(base,packet,respond)
        before=ledger24.fingerprint(base)
        t=base['round022']
        r=t.get('arrival24',{})
        initial=r.get('declined','anticipation' if 'anticipate25'in t else 'repair' if r else 'ordinary')
        row=binds26.opportunity(base)
        original=legacy06.encode(base)
        assert t['sha256']==sha256(original).hexdigest()
        if 'expected'in spec:
            assert t['sha256']==spec['expected']
        before_faults=[v['faults'] for v in t['details']['approaches'] if v['faults']]
        record.update(original=t['sha256'],previous=initial,faults=before_faults,eligible=bool(row))
        if group=='development':
            assert row
            record['without']=ablate(base,packet,respond)
        log=[]
        p=binds26.plan(base,packet,respond,report=log)
        assert bool(row)==bool(log)
        assert before==ledger24.fingerprint(base) and hooks==state()
        record.update(changed=p is not base,report=log)
        if p is not base:
            assert row and before_faults and row['degree']==spec['degree'] and row['primary']==cfg['key']
            record.update(audit(base,p,row))
            record['omit']=sorted(packet['config']['rh_options']['omit'])
            if group=='development':
                record['refused']=adversarial(base,packet,respond,p)
                record['minimum']=earliest(base,p,row)
                assert before==ledger24.fingerprint(base)
        return p
    try:
        with patch.object(anticipate25,'plan',run):
            p=reader.round025(**cfg)
    except reader.NoReading as exc:
        record['declined']=[r['stage'] for r in exc.args[1]]
        record['new_decline']='original'in record
        return record
    finally:
        assert hooks==state() and anticipate25.plan is old
    verified=reader.verified25(p)
    result=reader.performance(p)
    assert result['midi']==sha256(verified).hexdigest()
    assert not result['summary']['physical']['unresolved_exact']
    if record['changed']:
        assert p['round024']['omit']==record['omit']
        assert result['events'][-1]['destination']['degree']==spec['degree']
        assert result['midi']!=record['original']
    else:
        assert result['midi']==record['original']
    record['result']=result['midi']
    return record


def summary(rows):
    return dict(requests=len(rows),played=sum('result'in r for r in rows),
                declined=sum('declined'in r for r in rows),
                new_declines=sum(r.get('new_decline',False) for r in rows),
                failed=sum('error'in r for r in rows),
                misses=sum(bool(r.get('faults')) for r in rows),
                eligible=sum(r.get('eligible',False) for r in rows),
                changed=sum(r.get('changed',False) for r in rows),
                designs=sorted({r['name'] for r in rows if r.get('changed')}),
                prior=Counter(r.get('previous') for r in rows if 'previous'in r))


def main(section):
    path=HERE/'frozen.json'
    payload=json.loads(path.read_bytes())
    assert payload==freeze()
    sha=digest(path)
    rows=[]
    for j,spec in enumerate(payload[section]):
        try:
            row=evaluate(section,spec)
        except Exception as exc:
            import traceback
            traceback.print_exc()
            row=dict(name=spec['name'],error=type(exc).__name__,detail=str(exc)[:160])
        rows.append(row)
        if (j+1)%12==0 or section=='development':
            print(j+1,summary(rows),flush=True)
    assert sha==digest(path) and payload==freeze()
    print(section,summary(rows))
    save(HERE/(section+'.json'),dict(frozen=sha,summary=summary(rows),results=rows))


if __name__=='__main__':
    main(sys.argv[1])
