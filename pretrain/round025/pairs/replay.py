"""Observe R024, with every preceding attack group read back from its emitted MIDI."""
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
from statistics import median
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
PLAYER=ROOT/'local/round024/player-5ac06f1b0ab5'
PIN='5ac06f1b0ab530d76316ace320ec006959fe39e583388021b2935e87de5644e3'
sys.path[:0]=[str(PLAYER),str(HERE),str(HERE.parent/'opening')]
import panel
import pairs25 as law


def inspect(p):
    import reader,keyaudit
    from r022.gesture.gesture22 import opening
    ledger=reader.performance(p)
    raw=reader.verified24(p)
    notes,tempo,ppq=keyaudit.decode(raw)
    assert ledger['midi']==sha256(raw).hexdigest()
    assert not ledger['summary']['physical']['unresolved_exact']
    time=keyaudit.clock(tempo)
    slots=ledger['slots']
    contacts=ledger['contacts']
    history=[]
    periods=[]
    rows=[]
    barred={k for item in p['cadential']['cadences'] for k in (item['approach'],item['arrival'])}
    barred.update(k for r in p['round024']['details']['approaches'] for k in (r['slot'],r['slot']+1))
    for a,b,*_ in p['counterpoint']['required_motion']:
        barred.update((a,b))
    for i,e in enumerate(ledger['events']):
        tick=e['tick']
        group=e['slots']
        slot=group[0]
        next_tick=slots[group[-1]]['stop']
        seconds=lambda t:(time(t)-time(tick))/(1.e6*ppq)
        span=seconds(next_tick)
        bass=e['pitch']
        parts=[(m,seconds(a),seconds(b)) for a,b,m,h in notes if h==2 and b>tick and a<next_tick]
        hits=sorted((t,m,u) for m,t,u in parts if m>=max(48,bass+3) and 0<=t<=min(.24,span-.061))
        item=law.observe(bass,span,parts)
        length=(next_tick-tick)/ppq
        if item and not item['early']:
            assert len(hits)==2
            line=p['voicelines'][slot]
            fresh=[n for n in contacts if n['hand']=='R' and tick<=n['start']<next_tick]
            trouble=[label for label,value in (
                ('split',len(group)!=1),('obligation',slot in barred),('omit',slots[slot]['omit']),
                ('prior',line.get('prior')),('gesture',line.get('action')!='base'),
                ('other_attacks',len(fresh)!=2),
                ('nonstructural',any(n['kind'] not in ('place','spread') for n in fresh))) if value]
            prediction=law.predict(bass,item['keys'],item['incoming'],length,
                median(periods[-6:]) if periods else .7,e['meter']['accent'],i,history)
            assert not prediction['automatic']
            rows.append(dict(status=item['status'],kind=item['kind'],eligible=not trouble,
                             up=prediction['probabilities']['up'],trouble=trouble))
            history.append((i,2,item['kind'],item['width']))
        elif len(hits)==3:
            on,k,off=zip(*hits)
            if len(set(k))==3 and max(k)-min(k)<=12 and min(off)>=on[-1]+.032:
                kind,width,_=opening(k,on)
                history.append((i,3,kind,width))
        periods.append(span/length)
    assert reader.verified24(p)==raw
    return dict(midi=ledger['midi'],events=len(ledger['events']),three=len(history)-len(rows),
                contacts=len(notes)),rows


if __name__=='__main__':
    os.chdir(PLAYER)
    import reader
    assert json.loads((PLAYER/'r024/manifest.json').read_text())['sha256']==PIN
    cases=[]
    total=[]
    for name in panel.CASES:
        start=25081 if name=='long' else 71102
        for seed in range(start,start+4):
            try:
                p=reader.chains(**panel.config(name,seed))
            except reader.NoReading as exc:
                cases.append(dict(name=name,seed=seed,declined=[r['stage'] for r in exc.args[1]]))
                continue
            record,rows=inspect(p)
            cases.append(dict(name=name,seed=seed,**record,n=len(rows)))
            total.extend(rows)
    out=dict(cases=cases,archive=PIN,source=sha256(Path(panel.__file__).read_bytes()).hexdigest())
    out['inner_exclusions']={kind:Counter(t for r in total if r['kind']==kind and r['status']=='inner'
                                         for t in r['trouble']) for kind in law.KINDS}
    for key,subset in (('all',total),('uncomplicated',[r for r in total if r['eligible']])):
        out[key]={name:Counter(r['kind'] for r in subset if r['status']==name)
                  for name in ('free','inner','released','other')}
        print(key,out[key])
    (HERE/'replay.json').write_text(json.dumps(out,indent=1,sort_keys=True)+'\n')
