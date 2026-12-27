"""Post-hoc audit of the two changes without a crossing in the accepted trace."""
from collections import Counter
from pathlib import Path
import json,sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import stock,tilt


def diagnose(arm,expected):
    import voice14,reader
    attempts=Counter()
    gates=Counter()
    with tilt.direction(arm,True):
        decide=voice14.Player.decide14
        def observe(player,i,head,base,features):
            result=decide(player,i,head,base,features)
            if head==1 and len(base)==3:
                d=player.log[-1]['diag33']
                if d['allow']:
                    attempts[i]+=1
                    if d['k']!=d['original']:
                        gates[(i,d['original'],d['k'])]+=1
            return result
        with patch.object(voice14.Player,'decide14',observe):
            p=reader.chains(**expected['cfg'])
    midi=reader.verified31(p)
    assert stock.sha256(midi).hexdigest()==expected['midi']
    successful=[r['slot'] for r in p['voicelines'] if r.get('diag33',{}).get('allow')]
    assert all(r['diag33']['k']==r['diag33']['original'] for r in p['voicelines'] if r.get('diag33'))
    return dict(arm=arm,midi=expected['midi'],attempts=attempts,
                switched=[[i,a,b,n] for (i,a,b),n in sorted(gates.items())],
                retained_opportunities=successful,
                fingering_retry_slots=[i for i,reason in p['fingering']['retries']])


if __name__=='__main__':
    stock.start()
    rows=[json.loads(line) for line in (stock.OUT/'wide.jsonl').read_text().splitlines()]
    cases=[diagnose(i['arm'],i['row']) for i in rows if i['row']['cfg']['meter']=='6/8'
           and i['row']['cfg']['seed']==33008]
    assert len(cases)==3
    (stock.HERE/'withdrawn.json').write_text(stock.serial(cases,1)+'\n')
    for c in cases:
        print(c)
