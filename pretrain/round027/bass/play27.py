"""Private assay. Each accepted turn is made and verified by the frozen reader itself."""
from collections import Counter
from fractions import Fraction as Q
from hashlib import sha256
import json
import os
from pathlib import Path
import statistics
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT/'local/round027/bass'
PLAYER = ROOT/'local/round026/player-536b00dd570f'
MANIFEST = '1dd1da830f6ec442f440522f681c48dc97b5dab23d6ec5aa6a6ff881dd7d86e9'
sys.path[:0] = [str(HERE),str(ROOT/'pretrain/round024')]
import space27
from collect27 import upper
from check_turn import compare

CYCLE = 'G2 C3 E3:6 D3 | G2 C3 F3 D3 | G2*2 C3*2'
LINES = {
    'exchange': dict(text=CYCLE),
    'arches': dict(text='C3 E3:6 D3 G2 | C3 F3 D3 G2 | C3*4'),
    'sequences': dict(text='A2 D3 F3:6 E3:6 | A2 D3 G3 E3:6 | F3 D3 G2 C3'),
    'stride': dict(text='C3 D3 F3 A2 | D3 G2 E3:6 D3 | G2*2 C3*2'),
    'triple': dict(key='G',meter=3,text='G2 C3 D3 | G2 E3:6 C3 | A2 D3 B2:6 | C3 D3 G2'),
    'french': dict(text=CYCLE,school='couperin'),
    'quick': dict(text=CYCLE,bpm=160),
    'low': dict(text='G2 C2 E2:6 D2 | G2 C2 F2 D2 | G2*2 C2*2'),
    'off': dict(text=CYCLE,florid=0),
    'organ': dict(text=CYCLE,instrument='organ'),
    'light': dict(text=CYCLE,light=list(range(10))),
}
SEEDS = tuple(range(27201,27209))
UPPER_WEIGHTS = json.loads((HERE/'weights.json').read_bytes())['models']['upper']
NEGATIVE = ('low','quick','off','organ','light')


def sealed():
    raw = (PLAYER/'r026/manifest.json').read_bytes()
    assert sha256(raw).hexdigest()==MANIFEST
    for name,digest in json.loads(raw)['files'].items():
        assert sha256((PLAYER/name).read_bytes()).hexdigest()==digest, name
    bank = json.loads((ROOT/'pretrain/round024/bank/weights.json').read_bytes())
    for name in ('lower','lower_clock','transfer'):
        assert json.loads((PLAYER/'r024/bank'/(name+'.json')).read_bytes())==bank[name]
    os.chdir(PLAYER)
    sys.path.insert(0,str(PLAYER))


def emit(p, active, check, slot, heads):
    import reader, keyaudit
    log = active['round024']['pince']
    choice, = [r for r in log['decisions'] if r['event']==log['event']]
    i = log['event']
    first,aux,back = choice['notes']
    before,(m,t,d,_),after = p['bass'][i-1:i+2]
    x = dict(bass=m,duration=d,beat=slot.beat,prev=before[0],prev_d=before[2],nxt=after[0],next_d=after[2])
    assert space27.support(x)
    u = upper(Q(first[0],960),d,m,heads)
    _,tempos,ppq = keyaudit.decode(reader.verified24(active))
    clock = keyaudit.clock(tempos)
    def ms(a,b):
        return (clock(b)-clock(a))/(1000*ppq)
    right = [(round(a*960),round(b*960),k) for a,b,k,_ in heads]
    around = [k-m for a,b,k in right if b>first[0] and ms(back[0],a)<65]
    during = [ms(first[0],a) for a,b,k in right if b>first[0] and a < back[1]]
    close = min(around,default=None)
    # Allow ~1 tick for rounding each boundary of a protected interval.
    assert close is None or close >= 9
    assert not any(60 < v < check['return_ms']+63 for v in during)
    assert check['sustain_ms']>=309 and check['share']>=.549
    assert check['fingers'][0]==check['fingers'][2]!=check['fingers'][1]
    return dict(check,d=d,heads=u,lowest_interval=close,
                nearby_attacks=sum(0<=v<=check['return_ms']+65 for v in during),
                default=choice['prob']['mordent'],quiet=space27.quiet(u),joint=space27.rank(x,u),
                upper_only=sum(w*v for w,v in zip(UPPER_WEIGHTS,space27.vector(x,u),strict=True)),
                digest=log['reference'],output=active['round024']['sha256'])


def assay(cfg,repeat):
    import reader, figures
    from r024.bank import turn24
    p = reader.chains(**cfg)
    ordinary = turn24.apply(p)
    standard = compare(p,ordinary)
    if repeat:
        assert reader.verified24(ordinary)==reader.verified24(reader.chains(**cfg,pince={}))
    log = ordinary['round024']['pince']
    slots = {s.event:s for s in figures.read(p['expanded'],p['sig'],p['meter'])['slots'] if not s.part}
    heads = [(Q(round(n['on']*960),960),Q(round(n['end']*960),960),n['m'],False)
             for n in p['actions'] if n['hand']=='R']
    vetoes = Counter()
    played = []
    eligible = 0
    for row in log['decisions']:
        if 'notes' not in row:
            vetoes[row['reason']]+=1
            continue
        i = row['event']
        eligible += 1
        q = turn24.apply(p,event=i)
        passed = compare(p,q)
        if passed:
            if repeat:
                direct = reader.chains(**cfg,pince=dict(event=i))
                assert reader.verified24(direct)==reader.verified24(q)
            played.append(emit(p,q,passed,slots[i],heads))
        else:
            vetoes[q['round024']['pince']['decisions'][0]['reason']]+=1
    if played:
        assert standard is not None
        ranked = max(played,key=lambda r:r['default'])
        assert ranked['event']==standard['event']
        comparable = [r for r in played if r['d']==ranked['d']]
        picks = {k:max(comparable,key=lambda r:r[k])['event'] for k in ('default','quiet','joint','upper_only')}
        picks.update(first=comparable[0]['event'])
    else:
        assert standard is None
        comparable,picks = [],{}
    return dict(events=len(log['decisions']),eligible=eligible,vetoes=vetoes,played=played,
                comparable=len(comparable),picks=picks)


def summarize(rows):
    result = {}
    for label in ['total',*LINES]:
        items = [r for r in rows if label=='total' or r['name']==label]
        ok = [r for r in items if r.get('played')]
        events = [v for r in ok for v in r['played']]
        out = result[label] = dict(requests=len(items),no_source=sum('error' in r for r in items),
             slots=sum(r.get('events',0) for r in items),eligible=sum(r.get('eligible',0) for r in items),
             verified=len(events),accepted=len(ok),several=sum(len(r['played'])>=2 for r in ok),
             choices=sum(r['comparable']>=2 for r in ok),
             changed={k:sum(r['picks'][k]!=r['picks']['default'] for r in ok) for k in ('first','quiet','joint','upper_only')})
        if label!='total':
            continue
        out.update(vetoes=sum((Counter(r.get('vetoes',{})) for r in items),Counter()),
                   minimum_return_ms=min(v['sustain_ms'] for v in events),
                   minimum_share=min(v['share'] for v in events),
                   minimum_gap=min(v['lowest_interval'] for v in events if v['lowest_interval'] is not None),
                   choices_mean={})
        for k in ('default','quiet','joint','first','upper_only'):
            picks = [v for r in ok if r['comparable']>=2 for v in r['played'] if v['event']==r['picks'][k]]
            if not picks:
                continue
            out['choices_mean'][k] = {name:statistics.mean(xs) if xs else None
                 for name in ('sustain_ms','lowest_interval','nearby_attacks') if
                 (xs:=[v[name] for v in picks if v[name] is not None])}
            out['choices_mean'][k]['silent'] = sum(v['lowest_interval'] is None for v in picks)
    return result


def main():
    sealed()
    import reader
    rows = []
    for name,line in LINES.items():
        for seed in SEEDS[:3] if name in NEGATIVE else SEEDS:
            cfg = dict(dict(seed=seed,key='C',meter=4,bpm=72),**line)
            try:
                result = assay(cfg,seed==SEEDS[0])
            except reader.NoReading as ex:
                result = dict(error=ex.args[0])
            if name in NEGATIVE:
                assert not result.get('played')
            rows.append(dict(result,name=name,seed=seed))
        print(name,sum(bool(r.get('played')) for r in rows if r['name']==name),flush=True)
    summary = summarize(rows)
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'panel.json').write_text(json.dumps(rows,indent=1,allow_nan=False)+'\n')
    results = dict(manifest=MANIFEST,seeds=SEEDS,summary=summary)
    (HERE/'playing.json').write_text(json.dumps(results,indent=1,allow_nan=False)+'\n')
    print(summary['total'])


if __name__ == '__main__':
    main()
