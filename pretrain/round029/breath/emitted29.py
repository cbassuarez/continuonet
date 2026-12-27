"""Physical control panel. Never supply the diagnostic fit to the player."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json,os,sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
OUT=ROOT/'local/round029/breath'
PLAYER=ROOT/'local/round028/player-63e9d31926b2'
PINS={'local/round028/player-63e9d31926b2.zip':'33135910ab80b8ee31210887d2e33d3935ab1df51ab4dd0fa00c8d204688f7c0',
      'local/round028/player-63e9d31926b2/r028/manifest.json':'a696ba71a8da3dc61f4210c4610cb253a7bed4bf0b8fb77fec8ce741c1fc6681',
      'pretrain/round028/hand/frozen.json':'f249b921eeac3e75f8f45b4346c35d759b329bc9d60b1044250f2bcf913fef6a',
      'pretrain/round028/hand/additional.json':'40c4925bf1ef3be6ee2c474b96dc35982cf392d24504541ca60f4eec91b62990',
      'pretrain/round028/hand/integrated.json':'7c4f1bfa82ea502de9505120fa91e4ea1ec119c7cf9e2006c079905afa8f45b3',
      'pretrain/round027/travel/confirmed.json':'94a2e3ad18ded85a105070b68b08bcf5bf8d72118cdc155aa4f8ec098067e1aa'}
sys.path.insert(0,str(HERE))
import entry29 as study


def start():
    for name,digest in PINS.items():
        assert sha256((ROOT/name).read_bytes()).hexdigest()==digest,name
    manifest=json.loads((PLAYER/'r028/manifest.json').read_bytes())
    for name,digest in manifest['files'].items():
        assert sha256((PLAYER/name).read_bytes()).hexdigest()==digest,name
    os.chdir(PLAYER)
    sys.path.insert(0,str(PLAYER))


def observe(p,sites):
    import reader,keyaudit
    raw=reader.verified28(p)
    ledger=reader.performance(p)
    assert not ledger['summary']['physical']['unresolved_exact']
    notes,tempo,ppq=keyaudit.decode(raw)
    assert ppq==960
    clock=keyaudit.clock(tempo)
    at=lambda v:round(clock(v)/ppq)
    contacts=[(m,at(a),at(b),h) for a,b,m,h in notes]
    upper=[(m,a,b) for m,a,b,h in contacts if h==2]
    proxy=[(m,a,b) for m,a,b,h in contacts if h!=0]
    bass=sorted((a,b,m) for m,a,b,h in contacts if h==0)
    anchors=[(a,b) for a,b,m in bass]
    assert len(bass)==len(p['bass'])
    plan=[]
    for i,(key,t,d,_) in enumerate(p['bass']):
        grp=[s for s in p['structure'] if s['event']==i]
        def role(s):
            return '53' if s['role']=='_' else s['role']
        assert bass[i][0]==at(round(t*ppq)) and bass[i][-1]==key
        plan.append(dict(b=key,d=d,accent=int(grp[0]['beat']==0),connected=True,
                family=role(grp[0]),end_family=role(grp[-1]),pcs=tuple(grp[0]['pcs']),
                end_pcs=tuple(grp[-1]['pcs']),figures=tuple((role(s),s['d'],tuple(s['pcs'])) for s in grp)))
    rows=[]
    for i in sites:
        join,=[r for r in ledger['joins'] if r['event']==i and p['structure'][r['slot']]['part']==0]
        r=join['R']
        cut=anchors[i][0]
        x,reason=study.before(plan,study.phase(plan),i,anchors,upper)
        second,other=study.before(plan,study.phase(plan),i,anchors,proxy)
        prior=max(b for m,a,b,h in contacts if a<cut)
        row=dict(midi=sha256(raw).hexdigest(),event=i,reason=reason,proxy_same=x==second and reason==other,
                 instrument=p['instrument'],all_gap=max(0,cut-prior)/1000,has_hold=bool(r['held']),
                 inner=bool(r['held_inner']),obligations=bool(join['obligations']),margin=r['min_margin_ms'],
                 gap=r['gap_ms'],breath=bool(r['breath']))
        if x is not None:
            t=study.first(upper,plan[i]['b'],cut)
            lead=x[len(study.CLOCK)]
            delay=t/1000 if t is not None else None
            row.update(lead=lead,wait=delay,same_gap=delay is not None and r['gap_ms'] is not None and
                abs(lead+delay-r['gap_ms'])<.01,entry=study.category(t),
                history=study.estimate(plan,i,anchors,upper)['wait20_60'],pressure=lead<45)
        rows.append(row)
    return rows


def summary(rows):
    eligible=[r for r in rows if r['reason'] is None]
    press=[r for r in eligible if r['pressure']]
    return dict(total=len(rows),held=sum(r['has_hold'] for r in rows),inner=sum(r['inner'] for r in rows),
            obligations=sum(r['obligations'] for r in rows),
            all_gap45=sum(r['all_gap']>=45 for r in rows),mechanical_breath=sum(r['breath'] for r in rows),
            matching_proxy=sum(r['proxy_same'] for r in rows),supported=len(eligible),pressure=len(press),
            same_gap=sum(r['same_gap'] for r in eligible),wait20_60=sum(r['entry'] in (1,2) for r in eligible),
            pressure_waits=sum(r['entry'] in (1,2) for r in press),
            predicted=sum(r['history'] for r in eligible),excluded=Counter(r['reason'] for r in rows if r['reason']))


def pairs():
    import reader,keyaudit
    seen=json.loads((ROOT/'pretrain/round027/travel/confirmed.json').read_bytes())
    approved=json.loads((ROOT/'pretrain/round028/hand/integrated.json').read_bytes())['breath']
    for prev in approved:
        case,=[r for r in seen['pilot']+seen['fresh'] if (r['name'],r['cfg']['seed'])==(prev['name'],prev['seed'])]
        a=reader.chains(**case['cfg'])
        b=reader.chains(**case['cfg'],breath=True)
        i=prev['event']
        first,second=[observe(p,[i])[0] for p in (a,b)]
        assert (first['midi'],second['midi'])==(prev['original'],prev['played'])
        x,tx,q=keyaudit.decode(reader.verified28(a))
        y,ty,k=keyaudit.decode(reader.verified28(b))
        assert tx==ty and q==k==960
        assert sorted(r for r in x if r[3]!=2)==sorted(r for r in y if r[3]!=2)
        assert a['registration']==b['registration']
        assert first['all_gap']==second['all_gap'] and second['breath'] and 55<=second['gap']<57
        yield dict(name=prev['name'],before=first,after=second)


def main():
    start()
    import reader
    controls=list(pairs())
    print('paired',len(controls),flush=True)
    rows=[]
    failures=[]
    for panel in ('frozen','additional'):
        cases=json.loads((ROOT/'pretrain/round028/hand'/(panel+'.json')).read_bytes())['items']
        for case in cases:
            cfg=case['cfg']
            try:
                p=reader.chains(**cfg)
            except reader.NoReading:
                failures.append(case['name'])
                continue
            if cfg.get('clauses'):
                sites=cfg['clauses']
                role='clauses'
            else:
                n=sum(s['cycle']==0 and not s['part'] for s in p['structure'])
                sites=[n*j for j in range(1,cfg['passes'])]
                role='return'
            rows.extend(dict(r,name=case['name'],seed=cfg['seed'],role=role) for r in observe(p,sites))
        print(panel,len(rows),len(failures),flush=True)
    groups={k:summary([r for r in rows if k in (r['instrument'],r['role'],'total')])
                 for k in ('total','organ','harpsichord','return','clauses')}
    data=dict(pins=PINS,declines=failures,observed=groups,controlled=controls)
    OUT.mkdir(parents=True,exist_ok=True)
    for path,body in ((OUT/'panel.json',rows),(HERE/'emitted.json',data)):
        path.write_text(json.dumps(body,indent=1,allow_nan=False)+'\n')
    print(groups['total'])


if __name__=='__main__':
    main()
