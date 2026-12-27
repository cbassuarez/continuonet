"""Reader-level check. Edit one of two occurrences without changing the written ground."""
from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from run_test import OLD,PINS,OUT,digest
from material import scope,reader,acoustics11,keyaudit,substitution15
from run import obligations,note

cfg=OLD[7]['first'].copy()
cfg['rh_options']=dict(school=cfg.pop('school'))
assert cfg.pop('florid')==1
cases={'before':dict(silent=[2]),'arrival':dict(silent=[3]),
       'bass':dict(hands=[[2,0,1,'solo']]),'tacet':dict(hands=[[3,0,1,'tacet']]),
       'partial':dict(hands=[[2,.5,1,'solo']])}


def trial(name,edit):
    # Use the site filters with distinct addresses for the two written rounds.
    def project(p):
        sec=scope['record'].clock(p)[1]
        at=lambda x:sec(round(x*960)/960)
        times=[at(b[1])for b in p['bass']]
        end=at(p['length'])
        out=[[n['m'],at(n['on']),at(n['end']),int(u)] for n,u in zip(p['actions'],acoustics11.registered(p),strict=True)]
        if 'hands' in edit:
            return scope['bare'](out,[n['hand']=='R'for n in p['actions']],times,times[1:]+[end],
                                 edit['hands'],len(times),False)
        return scope['silence'](out,times,end,edit['silent'],len(times),False)
    try:
        p=reader.chains(**cfg,continuation=dict(after=None,keep=8),projection=project)
    except reader.NoReading as e:
        return dict(name=name,reason=str(e))
    hand=p['round024']['join29']
    part=hand['after']['body']['physical']
    keys=part['rows']
    raw=sorted(map(note,keys)),part['tempo'],960
    assert keyaudit.scan(*raw)['passed'] and substitution15.verify(*raw,keys)
    clock=keyaudit.clock(part['tempo'])
    cut=clock(part['cut'])/960000000
    delivered=sorted((m,s,min(e,cut)) for m,s,e,_ in project(p) if s<cut-.01)
    scheduled=sorted((m,clock(a)/960000000,clock(b)/960000000)for a,b,m,_ in raw[0])
    assert all(m==n and abs(a-u)<1e-8 and abs(b-v)<1e-8
               for (m,a,b),(n,u,v) in zip(delivered,scheduled,strict=True))
    moves,_,_=obligations(p,part,8,{2,3})
    assert [w['event']for w in moves]==[3,7]
    assert moves[0]['faults'] and moves[0]['directed_edit'] and not moves[1]['directed_edit']
    return dict(name=name,mode=hand['mode'],moves=moves,ledger=digest(part),schedule=digest(delivered))


rows=[]
for name,edit in cases.items():
    row=trial(name,edit)
    rows.append(row)
    print(name,row.get('reason')or(row['mode'],row['moves'][1]['faults']),flush=True)
payload=dict(pins=PINS,inputs=digest([cfg,cases]),rows=rows)
(OUT/(PINS['player'][:12]+'-mixed.json')).write_text(json.dumps(payload,indent=1,allow_nan=False)+'\n')
