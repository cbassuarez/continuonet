"""Post hoc regression for directed requests and projection cuts on small existing examples."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from capture61 import *
from common import save
init61()
import reader
from r024.strokes import strokes24 as st
from r024 import ledger24
from r058 import order58

def projection(p):
    notes,tempo,_=st.keyaudit.decode(reader.verified61(p))
    clock=st.keyaudit.clock(tempo)
    return [(m,clock(a)/960000000,clock(b)/960000000,1)for a,b,m,h in notes if h!=2]

def trial(cfg,event,kind):
    args=deepcopy(cfg)
    if kind=='projected':args.update(continuation=dict(keep=None),projection=projection)
    elif kind=='lookahead':args.update(continuation=dict(keep=1))
    else:assert kind=='direct'
    p=order58.completed(reader.chains(**args))
    q=reader.chains(**args,stroke=dict(mode='alternate',event=event))
    log=q['strokes24']
    assert log['requested']==event and log['reference']==p['round024']['sha256']
    assert st.verify(q)==reader.verified61(q)
    if kind=='direct':
        assert log['applied']==1 and log['change']['event']==event
        assert 'reduced61'in log['change']
    else:
        assert log['applied']==0
        assert reader.verified61(q)==reader.verified61(p)
        assert ledger24.canonical(q['round024']['join29'])==ledger24.canonical(p['round024']['join29'])
        if kind=='lookahead':assert all(d['reason']=='lookahead'for d in log['declines'])
        if kind=='projected':
            assert not any(n['track']==2 for n in q['round024']['join29']['after']['body']['physical']['rows'])
    return dict(instrument=p['instrument'],kind=kind,event=event,status=log['status'],
                source=log['reference'],midi=log['sha256'],declines=log['declines'])
if __name__=='__main__':
    jobs={k:cfg for k,cfg,*_ in cases(False)}
    out=[]
    for ins,e in (('harpsichord',0),('organ',1)):
        for kind in (('direct','projected','lookahead') if e else ('direct','projected')):
            record=trial(jobs['r024-figure-'+ins],e,kind)
            out.append(record)
            print(ins,e,kind,record['status'],flush=True)
    save(D/'controls.json',dict(archive=PIN,results=out))
