"""Observe execution and final contacts of the matched R033 / R034 reader requests."""
from hashlib import sha256
from pathlib import Path
import json,os,sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
OUT=ROOT/'local/round034/contacts'
SOURCE=ROOT/'pretrain/round033/behavior'
PINS={
 33:('646faf48671a','f9a231b02e526dd382467725d28baf17348c6da779c44b5ac29b37b1ce8966c4',
     '8aed82ab2e4043b88128615fb43ebb0ce86788cdd57e061d66d89faa869211dd'),
 34:('8b73aed4d16c','4ee217df1fd48d93955a36c4fb3e89c5826b62b9984e1fa3788879ea41cfe259',
     '272b7291fa35a7eab13f324d830453507d425982ad9e6e819ca588c7b9157808')}
INPUTS={'stock.py':'7035ed5bc3686be5c26cdee9df1d0c9165e88e91ea1fcec4795360b7b01b1539',
        'lifts.json':'afb3fd9776a5055bf849e95ce8802e017e405cbb9e1ff47a0a29c47a692c74a1'}


def start(v):
    if not __debug__:
        raise ValueError('Keep native assertions enabled')
    name,z,m=PINS[v]
    player=ROOT/f'local/round0{v}/player-{name}'
    meta=player/f'r0{v}/manifest.json'
    for k,h in INPUTS.items():
        assert sha256((SOURCE/k).read_bytes()).hexdigest()==h
    assert sha256(player.with_suffix('.zip').read_bytes()).hexdigest()==z
    assert sha256(meta.read_bytes()).hexdigest()==m
    manifest=json.loads(meta.read_bytes())
    for k,h in manifest['files'].items():
        assert sha256((player/k).read_bytes()).hexdigest()==h,k
    OUT.mkdir(exist_ok=True,parents=True)
    os.chdir(player)
    sys.path[:0]=[str(player),str(SOURCE)]
    import stock,reader
    assert Path(reader.__file__).parent==player
    return manifest['sha256']


def trial(v,cfg,r):
    import reader,voice15,mr09,assess10,keyaudit,substitution15
    capture=[]
    attempts=[]
    j=r['slot']
    def observed(code,line):
        f=sys._getframe(1).f_locals
        if code is mr09.verify.__code__ and line==391:
            capture.append(f['piece'])
        if code is voice15.conduct.__code__ and line==34:
            p=f['p']
            record=dict(attempt=f['attempt'],early=sorted(f['early']),deny=sorted(f['deny']),
                        active=[i for i in range(j-1,j+2) if p.log[i].get('simplified')],
                        attack=[(a,b) for a,b,m,h in f['notes'] if h==2 and m==74 and
                                a<23040 and b>20160],
                        family=p.log[j-1].get('family'),hold=p.log[j].get('clausula09',{}).get('held_at_start'),
                        requests=sorted([i,t,k,w] for (i,t,k),w in f['order'].items() if i>=j-1),
                        failed=[[e['tick'],e['reason']] for e in f['check'].get('failures',())])
            attempts.append((p.log,record))
    # Local source observation only. Both packages have identical line numbers
    # in conduct and verify, pinned above. No reader method is replaced.
    mon=sys.monitoring
    tool=mon.PROFILER_ID
    mon.use_tool_id(tool,'contact replay')
    mon.register_callback(tool,mon.events.LINE,observed)
    for func in (voice15.conduct,mr09.verify):
        mon.set_local_events(tool,func.__code__,mon.events.LINE)
    decline=None
    p=None
    try:
        p=reader.chains(**cfg)
    except reader.NoReading as error:
        decline=error.args[1]
    finally:
        for func in (voice15.conduct,mr09.verify):
            mon.set_local_events(tool,func.__code__,0)
        mon.register_callback(tool,mon.events.LINE,None)
        mon.free_tool_id(tool)
    if v==33:
        assert decline and decline[0]['stage']=='MR09 committed motions'
        p=capture[-1]
        data=assess10.encode(p)
        assert sha256(data).hexdigest()==r['midi']==decline[0]['sha256']
    elif p is not None:
        data=reader.verified34(p)
        mr09.verify(p,keyaudit.decode(data))
        physical=reader.performance(p)['summary']['physical']
        assert not physical['missing'] and not physical['unresolved_exact']
    else:
        return dict(declined=decline)
    notes,tempo,ppq=keyaudit.decode(data)
    assert ppq==960 and keyaudit.scan(notes,tempo,ppq)['passed']
    fingers=p['fingering']['assignments']
    assert substitution15.verify(notes,tempo,ppq,fingers)
    assert sorted((n['tick'],n['end'],n['pitch'],n['track']) for n in fingers)==notes
    voice=p['voicelines']
    last=next(k for k in range(len(attempts)-1,-1,-1) if attempts[k][0] is voice)
    first=max(k for k in range(last+1) if attempts[k][1]['attempt']==0)
    solves=[d for log,d in attempts[first:last+1]]
    assert not solves[-1]['failed']
    slots=[]
    for line,t in zip(voice,p['structure'],strict=True):
        h=line.get('close07',{})
        c=line.get('clausula09',{})
        slots.append(dict(slot=line['slot'],beat=t['beat'],start=round(t['t']*ppq),d=t['d'],
            voicing=t['voicing'],action=line['action'],family=line.get('family'),
            simplified=line.get('simplified',False),withdrawals=len(line.get('withdrawals15',[])),
            hit=h.get('result'),target=h.get('end'),path=list(zip(h.get('onsets',()),h.get('keys',()),strict=True)),
            destination=c.get('destination'),extension=[o[:3] for o in c.get('extension',[])],
            holds=c.get('held_at_start',[]),arrival=c.get('boundary'),earlier=line.get('earlier15'),
            lifts=line.get('lifts15')))
    return dict(notes=notes,tempo=tempo,fingers=fingers,sha=sha256(data).hexdigest(),slots=slots,
                groups=solves,revoice=[q['slot'] for q in p['fingering'].get('revoiced19',())],
                rejected=bool(decline),index=j,key=p['key'],seed=p['seed'])


def main(v):
    pin=start(v)
    import stock
    inputs=json.loads((SOURCE/'lifts.json').read_text())
    with (OUT/f'traces{v}.jsonl').open('w') as f:
        for j,r in enumerate(inputs['rows']):
            cfg=stock.config(r['grid'],r['meter'],r['seed'],style=r['style'])
            evidence=trial(v,cfg,r)
            print(j,r['grid'],r['meter'],r['style'],len(evidence.get('groups',())),flush=True)
            print(stock.serial(dict(pin=pin,cfg=cfg,evidence=evidence)),file=f,flush=True)


if __name__=='__main__':
    main(int(sys.argv[1]))
