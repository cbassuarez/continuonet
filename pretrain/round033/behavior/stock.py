"""Bounded comparisons of existing R031 requests, no player overrides."""
from hashlib import sha256
from pathlib import Path
import json,os,sys

for name in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','VECLIB_MAXIMUM_THREADS','OMP_NUM_THREADS'):
    os.environ[name]='1'
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
OUT=ROOT/'local/round033/behavior'
SEAL=ROOT/'local/round031/player-a3989ae6308c'
PINS={'zip':'77a7e48f9af4ec6aa5306d70cec829e0b9ea48dadc98c770f97e78ae44604169',
      'manifest':'d1b141bae1d694645ae162f072cc2e4d3ef4ea355ca635630ff10381604edf81',
      'coupling':'f4e66a6ec264d96d6b7a8c0213413c90920b1f23384599c25cc2161939e93571'}
LINES={'long':'C3*3 | E3:6*2 F3 | A2*3 | D3*2 G2',
       'quarter':'C3 E3:6 D3 | G2 C3 F3 | D3 G2 C3 | A2 D3 G2'}
PAIRS={'3/4':('chaconne','passacaille'),'6/8':('sicilienne','gigue')}
SEEDS=range(33001,33009)
SCHOOLS=('continuo','couperin','diruta','santamaria')


def start():
    if not __debug__:
        raise ValueError('Keep assertions enabled')
    manifest=SEAL/'r031/manifest.json'
    coupling=ROOT/'pretrain/round030/power/marginal.py'
    for path,key in ((manifest,'manifest'),(SEAL.with_suffix('.zip'),'zip'),(coupling,'coupling')):
        assert sha256(path.read_bytes()).hexdigest()==PINS[key],key
    meta=json.loads(manifest.read_bytes())
    for file,pin in meta['files'].items():
        assert sha256((SEAL/file).read_bytes()).hexdigest()==pin,file
    OUT.mkdir(exist_ok=True,parents=True)
    os.chdir(SEAL)
    sys.path[:0]=[str(SEAL),str(coupling.parent)]
    import reader
    assert Path(reader.__file__).parent==SEAL
    return meta['sha256']


def serial(x,indent=None):
    return json.dumps(x,sort_keys=True,allow_nan=False,default=lambda n:n.item(),indent=indent)


def digest(x):
    return sha256(serial(x).encode()).hexdigest()


def config(grid,meter,seed,school='continuo',style='unspecified',**kw):
    return dict(dict(text=LINES[grid],meter=meter,bpm=78,key='C',finish='C3*3',passes=2,
                     instrument='harpsichord',school=school,seed=seed,style=style),**kw)


def run(cfg):
    import reader,keyaudit,substitution15,priority
    try:
        p=reader.chains(**cfg)
    except reader.NoReading as err:
        return dict(cfg=cfg,decline=[s.get('stage') for s in err.args[1]])
    raw=reader.verified31(p)
    notes,tempo,ppq=keyaudit.decode(raw)
    assert ppq==960 and keyaudit.scan(notes,tempo,ppq)['passed']
    assert substitution15.verify(notes,tempo,ppq,p['fingering']['assignments'])
    log=p['round024']
    assert log['style']==cfg['style'] and p['mr06']['style']==priority.dance(cfg['style'])
    sig=p.get('time_signature',[int(p['meter']),4])
    meter=f'{sig[0]}/{sig[1]}'
    upper=[(a,b,m) for a,b,m,h in notes if h==2]
    left=[(a,b,m,h) for a,b,m,h in notes if h!=2]
    slots=[]
    assert len(p['structure'])==len(p['voicelines'])
    for i,(s,r) in enumerate(zip(p['structure'],p['voicelines'])):
        assert i==r['slot']
        tick=round(s['t']*ppq)
        off=round((s['t']+s['d'])*ppq)
        u=[(a,b,m) for a,b,m in upper if tick<=a<off]
        onset=sorted(a for a,b,m in u)
        pitch=sorted(m for a,b,m in u)
        pos=priority.position(meter,s['beat'])
        prior=r.get('priority05',[])
        assert all(t['scores'][0]['site']['signature']==meter for t in prior)
        details={str(t['head']):dict(delta=t['tilt'],n=len(t['ranks']),
                                     k=t['chosen'],pr=t['probabilities']) for t in prior}
        gate=r.get('entry_probs')
        if gate:
            assert r.get('entry14') in ('free','plain','ornament')[:len(gate)]
        if '1' in details:
            assert gate==details['1']['pr']
        slots.append(dict(i=i,tick=tick,beat=s['beat'],pulse=pos['pulse'],phase=pos['phase'],
                          family=r.get('family'),label=r.get('type'),path=r['action'],
                          entry=r.get('entry14'),pr=gate,priority=details,diag=r.get('diag33'),
                          heard=r.get('heard20',{}).get('activity'),n=len(u),attack=onset,
                          pitch=pitch,u=digest(u)))
    return dict(cfg=cfg,style=p['mr06']['style'],meter=meter,midi=sha256(raw).hexdigest(),
                upper=digest(upper),left=digest(left),tempo=digest(tempo),notes=digest(notes),
                upper_pitch=digest(sorted(m for a,b,m in upper)),right=len(upper),
                upper_attacks=digest(sorted(a for a,b,m in upper)),assignment=digest(p['fingering']['assignments']),
                omission=log['omit'],allocation=log['allocation'],slots=slots,
                registration=digest(p['registration']),bar=log.get('bar25'),clock=tempo,
                bass=left,fingers=p['fingering']['assignments'])


def jobs():
    for grid in LINES:
        for meter,arms in PAIRS.items():
            for school in SCHOOLS:
                for seed in (SEEDS if school=='continuo' else SEEDS[:2]):
                    for style in ('unspecified',*arms):
                        yield config(grid,meter,seed,school,style)
    for name in ('ciaccona','Chaconne','passacaglia','siciliana','siciliano','Sicilienne',
                 'siciliene','chaconne and passacaille','notchaconne','mystery'):
        meter='6/8' if 'sicil' in name.lower() else '3/4'
        yield config('quarter',meter,SEEDS[0],style=name)
    for style in ('unspecified','chaconne'):
        yield config('quarter',3,SEEDS[0],style=style)
    for meter,arms in PAIRS.items():
        for control in (dict(florid=0),dict(light=[0,2,3,6,10]),dict(instrument='organ')):
            for style in ('unspecified',*arms):
                yield config('quarter',meter,SEEDS[0],style=style,**control)
        for seed in SEEDS[:2]:
            for source in (('meter','pachelbel-p43','bach-bwv582') if meter=='3/4' else ('meter','bach-bwv1031')):
                yield config('long',meter,seed,upper=source)


def load():
    return {serial(row['cfg']):row for row in map(json.loads,(OUT/'stock.jsonl').read_text().splitlines())}


def main():
    pin=start()
    jobs_list=list(jobs())
    assert len({serial(cfg) for cfg in jobs_list})==len(jobs_list)
    print(pin,len(jobs_list),flush=True)
    with (OUT/'stock.jsonl').open('w') as file:
        for i,cfg in enumerate(jobs_list):
            row=run(cfg)
            print(serial(row),file=file,flush=True)
            if i%20==0 or 'decline' in row:
                print(i,row.get('decline',row.get('style')),flush=True)


if __name__=='__main__':
    main()
