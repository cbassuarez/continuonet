"""Additional transposed closing panel, distinct meter and practices."""
from collections import Counter
import json
import os
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from check_arrival import confirm

LINES={
    'Am':'A2*1.5 D3*1.5 | E3:#*3 | A2*3 | G2*3 | D2:6*3 | F2:763*3 | E2:',
    'Em':'E3*1.5 A2*1.5 | B2:#*3 | E3*3 | D3*3 | A2:6*3 | C3:763*3 | B2:',
    'Fm':'F2*1.5 Bb2*1.5 | C3:n3*3 | F2*3 | Eb3*3 | Bb2:6*3 | Db3:763*3 | C3:',
}
SHORT={
    'Bm':'B2*1 E3*1 | F#3:#*2 | B2*1 A2*1 | E3:6*2 | G3:763*2 | F#3:',
    'Gm':'G2*1 C3*1 | D3:#*2 | G2*1 F2*1 | C3:6*2 | Eb3:763*2 | D3:',
    'Cm':'C3*1 F3*1 | G3:n3*2 | C3*1 Bb2*1 | F2:6*2 | Ab2:763*2 | G2:',
}


def main(player,short=False):
    os.chdir(player)
    sys.path.insert(0,str(player))
    import reader
    failures=[]
    report={}
    lines,seeds,meter,group,label=(SHORT,range(25631,25639),'2/4','simple_duple','short') if short else (
                                   LINES,range(25341,25349),'6/8','compound_duple','compound')
    for key,body in lines.items():
        r=report[key]=Counter()
        for seed in seeds:
            for quality in ('V','v'):
                third='853' if quality=='v' else '85n3' if key in ('Fm','Cm') else '85#3'
                text=body+third+('*2' if short else '*3')
                for inst in ('harpsichord','organ'):
                    r['requests']+=1
                    cfg=dict(text=text,key=key,meter=meter,bpm=92,seed=seed,timing='micro',
                             florid=.5 if seed%2 else 1,school='couperin' if seed%4<2 else 'continuo',instrument=inst)
                    if short:
                        cfg.update(bpm=76 if seed%2 else 106,florid=1,
                                   school='diruta' if seed%4<2 else 'santamaria')
                    try:
                        p=reader.chains(**cfg)
                    except reader.NoReading as err:
                        r['declined']+=1
                        failures.append([key,seed,quality,inst,[a['stage'] for a in err.args[1]]])
                        continue
                    faults=confirm(p,quality)
                    t=p['round024']
                    assert all(m['group']==group for m in t['meter'])
                    r['played']+=1
                    if 'coverage24' in t:
                        r['coverage']+=1
                    if 'reserved24' in t:
                        r['reserved']+=1
                    if faults:
                        failures.append([key,seed,quality,inst,faults,t.get('arrival24',{}).get('declined')])
                    else:
                        r['verified_arrival']+=1
                        if 'arrival24' in t:
                            r['repaired']+=1
                            if t['arrival24'].get('reach'):
                                assert t['arrival24']['refusals'] and not t['arrival24']['suppressed']
                                r['reach']+=1
                            if t['arrival24'].get('suppressed'):
                                r['withdrawn']+=1
        print(key,r,flush=True)
    (HERE/(label+'.json')).write_text(json.dumps(dict(model=player.name,summary=report,
                                        failures=failures),indent=2)+'\n')


if __name__=='__main__':
    main(Path(sys.argv[1]).resolve(),'--short' in sys.argv)
