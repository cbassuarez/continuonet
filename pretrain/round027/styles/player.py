"""Observe the frozen reader without interventions. Output aggregate descriptors only."""
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','VECLIB_MAXIMUM_THREADS'):
    os.environ[key]='1'
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
PLAYER=ROOT/'local/round026/player-536b00dd570f'
PIN='b8c1c3252a6f9bdb358cc9d0fa7d71028164336faf63970d33d15c05bb41d885'
STYLES=('sarabande','minuet','unspecified')
SEEDS=range(27071,27079)
GROUND=(('C3','A2'),('D3','B2:6'),('C3','E3:6'),('F3','A2'),('D3','G2'))


def config(beat,seed,style,instrument):
    source=' | '.join(f'{a}*{3-beat} {b}*{beat}' for a,b in GROUND)
    return dict(text=source,finish='C3*3',key='C',bpm=76,passes=1,meter='3/4',
                seed=seed,instrument=instrument,style=style,school='continuo',timing='micro')


def contacts(p,q):
    import reader,keyaudit,record
    midi=reader.verified26(p)
    notes,tempo,quarter=keyaudit.decode(midi)
    assert quarter==960 and keyaudit.scan(notes,tempo,quarter)['passed']
    right=[(a,b) for a,b,m,h in notes if h==2]
    bass=[n for n in notes if n[3]==0]
    sec=record.clock(p)[1]
    rows={}
    for tag,grace in (('literal',0.),('group',.06)):
        events=[]
        for bar in range(len(GROUND)):
            start=3*bar+(q-1)
            s,u=quarter*start,quarter*(start+1)
            a=next(v for v in p['structure'] if v['t']==start)
            assert a['d']==2
            anchor=[(on,off) for on,off in right if on>=s and sec(on/quarter)-sec(start)<=grace+1e-8]
            later=any(sec(start)+grace+1e-8<sec(on/quarter)<=sec(start+1)+grace+1e-8 for on,off in right)
            events.append(None if not anchor else int(not later and any(off>u for on,off in anchor)))
        rows[tag]=events
    return dict(hash=sha256(midi).hexdigest(),clock=sha256(json.dumps(tempo).encode()).hexdigest(),
                bass=sha256(json.dumps(bass).encode()).hexdigest(),**rows)


def main():
    assert __debug__
    assert sha256(PLAYER.with_suffix('.zip').read_bytes()).hexdigest()==PIN
    manifest=json.loads((PLAYER/'r026/manifest.json').read_bytes())
    for k,v in manifest['files'].items():
        assert sha256((PLAYER/k).read_bytes()).hexdigest()==v
    sys.path.insert(0,str(PLAYER))
    os.chdir(PLAYER)
    import priority,reader
    assert Path(reader.__file__).parent==PLAYER
    failures=[]
    comparisons={}
    outcomes={}
    details={}
    for instrument in ('harpsichord','organ'):
        for beat in (1,2):
            label=instrument+'-beat'+str(beat)
            counts=Counter()
            support={s:Counter() for s in STYLES}
            for seed in SEEDS:
                row={}
                for style in STYLES:
                    try:
                        p=reader.chains(**config(beat,seed,style,instrument))
                        row[style]=contacts(p,beat)
                        for arm in ('literal','group'):
                            decisions=row[style][arm]
                            support[style][arm+'_eligible']+=sum(d is not None for d in decisions)
                            support[style][arm+'_carry']+=decisions.count(1)
                    except reader.NoReading as err:
                        failures.append([label,seed,style,[e.get('stage') for e in err.args[1]]])
                details[label+'-'+str(seed)]=row
                if len(row)!=len(STYLES):
                    continue
                counts['pairs']+=1
                a,b,c=(row[k] for k in STYLES)
                counts['minuet_vs_unspecified_changed']+=b!=c
                for field in ('hash','bass','clock','literal','group'):
                    counts[field+'_changed']+=a[field]!=b[field]
                for tag in ('literal','group'):
                    both=[(x,y) for x,y in zip(a[tag],b[tag]) if x is not None and y is not None]
                    counts[tag+'_paired_sites']+=len(both)
                    counts[tag+'_new_carry']+=both.count((1,0))
                    counts[tag+'_lost_carry']+=both.count((0,1))
            comparisons[label]=counts
            outcomes[label]=support
    result=dict(checkpoint=PIN,normalization={s:priority.dance(s) for s in STYLES},
                attempts=len(SEEDS)*4*len(STYLES),failures=failures,comparisons=comparisons,
                decisions=outcomes,ordered=sha256(json.dumps(details,sort_keys=True).encode()).hexdigest())
    (HERE/'playback.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    (ROOT/'local/round027/styles/reader.json').write_text(json.dumps(details,sort_keys=True)+'\n')
    print('attempts',result['attempts'],'declines',len(failures),result['normalization'])


if __name__=='__main__':
    main()
