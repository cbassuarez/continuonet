"""Run one shared solve per request and observe the pre- and post-decision MIDI."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from itertools import product
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
PREVIOUS=ROOT/'pretrain/round024'
OUT=ROOT/'local/round025/anticipate'
PLAYER=ROOT/'local/round024/player-5ac06f1b0ab5'
PIN='5ac06f1b0ab530d76316ace320ec006959fe39e583388021b2935e87de5644e3'
sys.path[:0]=[str(PLAYER),str(HERE),str(PREVIOUS)]
from check_arrival import confirm
import check_reach
from check_compound import SHORT
import panel
os.chdir(PLAYER)
import reader,keyaudit,keybed,legacy06,substitution15,voice15
from r024 import arrival24,ledger24
import anticipate25 as api


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def save(path,obj):
    path.write_text(json.dumps(obj,allow_nan=False,sort_keys=True,indent=1)+'\n')


def read(path):
    return json.loads(path.read_text())


def lock():
    manifest=read(PLAYER/'r024/manifest.json')
    assert manifest['sha256']==PIN
    for k,v in manifest['files'].items():
        assert v==digest(PLAYER/k),k
    return dict(archive=PIN,files={p.name:digest(p) for p in [HERE/'anticipate25.py',HERE/'PLAN.md',
                HERE/'panel.py',HERE/'verify.py',PREVIOUS/'short.json',PREVIOUS/'reach.json',
                PREVIOUS/'check_arrival.py',PREVIOUS/'check_compound.py',PREVIOUS/'check_reach.py']})


def development():
    for case in read(PREVIOUS/'short.json')['failures']:
        yield case[0],case[2],check_reach.config(case,True)


def older():
    for case in read(PREVIOUS/'compound_before_reach.json')['failures']:
        yield 'compound_'+case[0],case[2],check_reach.config(case,False)
    for key,seed,degree,inst in product(SHORT,range(25631,25639),panel.DEGREES,panel.INSTRUMENTS):
        third='853' if degree=='v' else '85n3' if key=='Cm' else '85#3'
        cfg=dict(text=SHORT[key]+third+'*2',key=key,meter='2/4',bpm=76 if seed%2 else 106,seed=seed,
                 timing='micro',florid=1,school='diruta' if seed%4<2 else 'santamaria',instrument=inst)
        yield 'short_'+key,degree,cfg


def controls():
    cfg=dict(meter='4/4',bpm=80,timing='micro',seed=71102)
    yield 'ordinary',None,dict(cfg,text='C3*2 F2:6*2 | G2:7*2 C3*2',key='C')
    yield 'short312',None,dict(cfg,text='E3:53*2 F#3:#3*2 G3:6*2 | F#3:#3*3',key='Bm',meter='3/4')
    yield 'plain',None,dict(cfg,text='C3*2 F2:6*2 | Ab2:6*2 G2:85n3*2',key='Cm')
    yield 'inside',None,dict(cfg,text='C3*2 F2:6*2 | Ab2:763*2 G2:85n3*2 | C3*4',key='Cm')
    yield 'open',None,dict(cfg,text='C3*2 F2:6*2 | Ab2:763*2 G2:85n3*2',key='Cm',study={'mode':'reference'})


def state():
    return (keybed.Bed.commit,voice15.Player.finger,voice15.Player.prepare,
            arrival24.voice11.Player.ending,arrival24.play.perform,arrival24.handle)


def adversarial(base,packet,respond,cfg):
    before=ledger24.fingerprint(base)
    orig=state()
    class Stop(Exception):
        pass
    def interrupted(*args):
        assert voice15.Player.finger is not orig[1]
        raise Stop()
    with patch.object(arrival24,'handle',interrupted):
        try:
            api.plan(base,packet,respond)
        except Stop:
            pass
        else:
            raise AssertionError('Attempt was not interrupted')
    assert state()==orig and before==ledger24.fingerprint(base)
    with patch.object(api,'orders',lambda *args:{}):
        log=[]
        denied=api.plan(base,packet,respond,report=log)
    assert denied is base and not log[0]['selected'] and before==ledger24.fingerprint(base) and state()==orig
    return log[0]['reason']


def one(name,quality,cfg,interrupt=False):
    prior=state()
    record=dict(name=name,degree=quality,seed=cfg['seed'],instrument=cfg.get('instrument','harpsichord'))
    snapshots=[]
    def inspect(packet,respond):
        base,same=arrival24.initial(packet,respond)
        prev=base['round022']
        data=legacy06.encode(base)
        assert sha256(data).hexdigest()==prev['sha256']
        record['source']=prev['sha256']
        record['eligible']=api.opportunity(base) is not None
        record['old_faults']=[err for row in prev['details']['approaches'] for err in row['faults']]
        unchanged=ledger24.fingerprint(base)
        if interrupt:
            record['interruption_restored']=True
            record['denied']=adversarial(base,same,respond,cfg)
        log=[]
        offer=api.plan(base,same,respond,report=log)
        assert ledger24.fingerprint(base)==unchanged
        record['changed']=offer is not base
        if log and not record['changed']:
            record['reason']=log[0]['reason']
        assert record['eligible']==bool(log)
        if not record['old_faults']:
            assert offer is base
        snapshots.append((data,deepcopy(base['fingering']),base['registration'],base['key']))
        return offer,same
    with patch.object(reader,'initial',inspect):
        try:
            result=reader.chains(**cfg)
        except reader.NoReading as exc:
            assert not snapshots, 'New decline after offer'
            record['old_decline']=[r['stage'] for r in exc.args[1]]
            return record
    assert state()==prior
    (source,assignments,registration,home),=snapshots
    assert result['registration']==registration and result['key']==home
    trace=result['round024']
    data=reader.verified24(result)
    notes,tempo,ppq=keyaudit.decode(data)
    old,clock,res=keyaudit.decode(source)
    assert (tempo,ppq)==(clock,res)
    assert substitution15.verify(notes,tempo,ppq,result['fingering']['assignments'])
    record['result']=sha256(data).hexdigest()
    assert trace['sha256']==record['result']
    if quality:
        record['faults']=confirm(result,quality)
    else:
        reader.performance(result)
    if not record['changed']:
        assert source==data and assignments==result['fingering']
        return record
    assert record['eligible'] and source!=data and not record['faults']
    row=trace['anticipate25']
    assert row['source']==record['source'] and row['orders']
    cut=row['cut']
    pinned=lambda notes:sorted(n for n in notes if n[0]<cut or n[3]!=2)
    assert pinned(old)==pinned(notes)
    def locked(a):
        return [n for n in a['assignments'] if n['tick']<cut or n['hand']=='L']
    locked_source=locked(assignments)
    assert locked_source==locked(result['fingering']) and len(locked_source)==row['pinned']
    record.update(pinned=len(locked_source),transfers=sum('transfer' in r for r in locked_source),
                  restored=sum(x<cut for m,x,b,u in row['orders']),new=sum(x>=cut for m,x,b,u in row['orders']),
                  removed=len(set(old)-set(notes)),introduced=len(set(notes)-set(old)))
    # Only the ignored research folder receives generated MIDI of original exercises.
    for raw in (source,data):
        (OUT/(sha256(raw).hexdigest()+'.mid')).write_bytes(raw)
    return record


def summarize(rows):
    stats=Counter(requests=len(rows),old_declines=0,old_ok=0,eligible=0,repaired=0,remaining=0)
    for r in rows:
        if 'old_decline' in r:
            stats['old_declines']+=1
            continue
        stats['old_ok']+=not r['old_faults']
        stats['eligible']+=r['eligible']
        stats['repaired']+=r['changed']
        stats['remaining']+=bool(r.get('faults'))
    return dict(summary=stats,readings=rows)


def main():
    os.chdir(PLAYER)
    OUT.mkdir(parents=True,exist_ok=True)
    stamp=lock()
    known={tuple(r['case']):r for r in read(PREVIOUS/'reach.json')['cases']}
    if sys.argv[1:]==['dev']:
        dev=[one(*args,interrupt=i==0) for i,args in enumerate(development())]
        for row in dev:
            key=row['name'],row['seed'],row['degree'],row['instrument']
            assert known[key]['result']==row['source'] and row['changed']
        save(HERE/'frozen.json',dict(stamp,dev=dev))
        print('dev',summarize(dev)['summary'])
        return
    assert sys.argv[1:]==['evaluate']
    frozen=read(HERE/'frozen.json')
    assert all(frozen[k]==v for k,v in stamp.items())
    out={}
    for tag,cases in [('old',older()),('controls',controls()),('new',panel.requests())]:
        rows=[one(*args) for args in cases]
        if tag=='old':
            for row in rows:
                key=row['name'].split('_')[-1],row['seed'],row['degree'],row['instrument']
                if key in known:
                    assert known[key]['result']==row['source']
            assert sum(bool(r.get('old_faults')) for r in rows)==7
        out[tag]=summarize(rows)
        print(tag,out[tag]['summary'],flush=True)
        save(OUT/(tag+'.json'),out[tag])
    assert stamp==lock()
    save(HERE/'checks.json',dict(frozen=digest(HERE/'frozen.json'),**out))


if __name__=='__main__':
    main()
