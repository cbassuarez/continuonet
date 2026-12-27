"""Verify strict prefixes against absent future playing and a substituted clock."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
DEPTHS=(1,2,4,8,16)


def verify(memory, ticks, decoded):
    notes, tempo, ppq=decoded
    previous=memory(ticks,decoded)
    tally=Counter()
    for event,t in enumerate(ticks):
        prefix=[(a,b if b<t else t+30000,m,h) for a,b,m,h in notes if a<t]
        earlier=[x for x in tempo if x[0]<t]+[(t,500000)]
        scrubbed=memory(ticks, (prefix,earlier,ppq))
        for n in DEPTHS:
            expected=previous.prefix(event,depth=n)
            actual=scrubbed.prefix(event,depth=n)
            assert actual==expected, (event,n)
            assert all(d<0 and x<0 and x<y<=0 and a<b<=0
                       for d,x,y,m,h,a,b in actual['contacts'])
            tally['prefixes']+=1
        if event:
            assert previous.at(event-1)==scrubbed.at(event-1)
            tally['gate_checks']+=1
            assert 0<previous.at(event-1)['gate']<=1
        for lag in (8,16):
            if event>=lag:
                old=ticks[event-lag]
                earlier_rows=[r for r in notes if r[0]!=old]
                changed=memory(ticks,(earlier_rows,tempo,ppq))
                assert changed.prefix(event,depth=lag)!=previous.prefix(event,depth=lag)
                if all(b<t for a,b,m,h in notes if a==old):
                    assert changed.prefix(event,depth=lag-1)==previous.prefix(event,depth=lag-1)
                    tally['contrast_'+str(lag)]+=1
    return tally


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('player',type=Path)
    player=cli.parse_args().player.resolve()
    os.chdir(player)
    sys.path[:0]=[str(player),str(HERE.parent)]
    import reader, keyaudit
    from r024.memory24 import Memory
    from r024.ledger24 import evidence
    bank=json.loads((ROOT/'local/round023/validation/50e43788b5e3-full-modes.json').read_bytes())
    results=Counter()
    index=json.loads((ROOT/'local/round024'/('ledger-'+player.name)/'index.json').read_bytes())
    for test,saved in zip(bank['rows'],index['rows'][:175],strict=True):
        cfg=dict(test['config'],seed=saved['seed'])
        p=reader.chains(**cfg)
        data=reader.verified23(p)
        trace=p['round024']
        assert trace['sha256']==saved['sha256']
        if cfg['seed']!=test['out']['seed']:
            assert trace['coverage24']['suppressed']==saved['coverage']
            results['recovered_seed']+=1
        elif trace['sha256']!=test['out']['sha256']:
            assert trace['mode'] in ('shift','thin','breath','cross','choose')
            results['protected_differences']+=1
        assert evidence(p)==trace['evidence']
        decoded=keyaudit.decode(data)
        results+=verify(Memory,[round(q*960) for m,q,*_ in p['bass']],decoded)
        results['performances']+=1
        if results['performances']%40==0:
            print(results,flush=True)
    (HERE/'prefix.json').write_text(json.dumps(dict(model=player.name,**results),indent=2)+'\n')
    print(results)


if __name__=='__main__':
    main()
