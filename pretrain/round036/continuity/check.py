"""Same streaming jobs around a complete reading, isolated by sealed player version."""
from hashlib import sha256
from pathlib import Path
import json,os,subprocess,sys

for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS','MKL_NUM_THREADS'):
    os.environ[k]='1'
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
OUT=ROOT/'local/round036/continuity'
PINS={
    '34':('8b73aed4d16c','4ee217df1fd48d93955a36c4fb3e89c5826b62b9984e1fa3788879ea41cfe259',
          '272b7291fa35a7eab13f324d830453507d425982ad9e6e819ca588c7b9157808'),
    '36':('cda27cae649a','1381c4849d4257bfe8f5f8aafb67e65f43bcc8429a8dae0976a691e6e0ebc8c6',
          '88a8436f0fa14ea7307d7c2110e26196c87476a2aa0b23147017de40a07188fb')}
NAMES=('harpsichord-major','organ-minor')


def checked(path,pin):
    data=path.read_bytes()
    assert sha256(data).hexdigest()==pin,path
    return json.loads(data)


def projection(p):
    import record,acoustics11
    sec=record.clock(p)[1]
    return [[a['m'],sec(a['on']),sec(a['end']),int(r)]
            for a,r in zip(p['actions'],acoustics11.registered(p),strict=True)]


def one(cfg,request=None,render=False):
    import reader,keyaudit,substitution15
    from r024.ledger24 import fingerprint
    from r029.contact import contact29
    from r029 import join29
    proj=projection if render else None
    snap=fingerprint(request)
    try:
        p=reader.chains(**cfg,continuation=request,projection=proj)
    except reader.NoReading as decline:
        return dict(declined=decline.args[1]),None
    finally:
        assert fingerprint(request)==snap
        if hasattr(reader,'verified36'):
            from r036 import prepare36
            assert not prepare36._stream.get()
    raw=reader.verified34(p)
    notes,tempo,ppq=keyaudit.decode(raw)
    fingers=p['fingering']['assignments']
    assert ppq==960 and keyaudit.scan(notes,tempo,ppq)['passed']
    assert substitution15.verify(notes,tempo,ppq,fingers)
    t=p['round024']
    report=dict(midi=sha256(raw).hexdigest(),clock=fingerprint(tempo),
                source_keys=fingerprint(notes),source_hands=fingerprint(fingers),
                omitted=t['omit'],earlier=t.get('ground28',{}).get('earlier',False))
    if request is None:
        assert 'join29' not in t
        return report,None
    assert not report['earlier']
    join=t['join29']
    token=join['after']
    body=token['body']
    assert fingerprint(body)==token['digest']
    assert join['before']==(request.get('after') or {}).get('digest')
    assert body['closed']==(request.get('keep') is None)
    physical=body['physical']
    assert contact29._valid(physical)
    inc,_,_=join29.portion(p,raw,request.get('keep'),proj)
    offset=body['starts'][-1]
    rows=[contact29._shift(f,-offset) for f in physical['rows'] if f['tick']>=offset]
    keys=lambda seq:sorted((r['tick'],r['end'],r['pitch'],r['track']) for r in seq)
    assert keys(inc['rows'])==keys(rows) and body['physical']['cut']-offset==inc['cut']
    assert join['source']==report['midi'] and join['notes']==len(rows)
    report.update(mode=join['mode'],first=join['original'],keep=join['keep'],edits=join['edits'],
        before=join['before'],state=token['digest'],pause_ms=join['pause_ms'],contacts=len(rows),
        emitted_keys=fingerprint(keys(rows)),emitted_hands=fingerprint(rows),owed=body['owed'],
        resolved=join['resolved'],refusals=join['refusals'],full_join=fingerprint(join))
    return report,json.loads(json.dumps(token))


def stream(name,cfg):
    h=name.startswith('harpsichord')
    out={}
    out['open'],first=one(cfg,dict(keep=4))
    assert first
    out['middle'],second=one(cfg,dict(after=first,keep=4),render=h)
    assert second
    out['finish'],_=one(cfg,dict(after=second))
    if h:
        out['standalone'],_=one(cfg,{})
        out['preview'],token=one(cfg,dict(keep=2))
        assert token and token['body']['owed']==[[0,65]]
        conflict=dict(cfg,text='C3*3 | D3*1.5 G2*1.5',passes=1,key='C',finish='C3*3')
        out['conflict'],_=one(conflict,dict(after=token))
    return out


def worker(v):
    ident,z,m=PINS[v]
    player=ROOT/f'local/round0{v}/player-{ident}'
    assert sha256(player.with_suffix('.zip').read_bytes()).hexdigest()==z
    manifest=checked(player/f'r0{v}/manifest.json',m)
    for file,h in manifest['files'].items():
        assert sha256((player/file).read_bytes()).hexdigest()==h,file
    source=checked(ROOT/'local/round035/takes-study/source.json',
        '72bf4c1e36c29d7706d8a7fd43f7b758ac9f99410cd3a4e299a5da8f41305df2')['takes']
    saved=checked(ROOT/'pretrain/round035/takes.json',
        '44adcef549230f168e70a01077c639d8878fef99b2da8afd605b870859105ae5')['cases']
    os.chdir(player)
    sys.path.insert(0,str(player))
    import reader
    assert Path(reader.__file__).parent==player
    result=dict(pin=manifest['sha256'],cases={})
    for name in NAMES:
        cfg=source[name+'-base']['config']
        previous=None
        for repeat in range(2):
            routes=stream(name,cfg)
            whole,_=one(cfg)
            assert whole['midi']==saved[name+('-earlier' if v=='36' else '-base')]['sha256']
            assert whole['earlier']==(v=='36')
            for key,r in routes.items():
                if 'declined' not in r:
                    assert r['first']==saved[name+'-base']['sha256']
            summary=dict(stream=routes,whole=whole)
            print(v,name,repeat,{k:w.get('mode','declined') for k,w in routes.items()},flush=True)
            if previous is not None:
                assert previous==summary,(name,'leakage')
            previous=summary
        result['cases'][name]=summary
    (OUT/f'{v}.json').write_text(json.dumps(result,indent=1)+'\n')


def main():
    OUT.mkdir(exist_ok=True,parents=True)
    for v in PINS:
        subprocess.run([sys.executable,'-IB',str(HERE/'check.py'),v],check=True)
    old,new=[json.loads((OUT/f'{v}.json').read_text()) for v in PINS]
    report=dict(pins=[old['pin'],new['pin']],repetitions=2,cases={})
    for name in NAMES:
        x,y=[t['cases'][name] for t in (old,new)]
        assert x['stream']==y['stream']
        assert x['whole']['clock']==y['whole']['clock'] and x['whole']['midi']!=y['whole']['midi']
        report['cases'][name]=dict(identical_stream=x['stream'],whole34=x['whole'],whole36=y['whole'])
    conflict=report['cases'][NAMES[0]]['identical_stream']['conflict']
    assert conflict['declined'][0]['stage']=='continued hand'
    (HERE/'results.json').write_text(json.dumps(report,indent=1)+'\n')


if __name__=='__main__':
    if not __debug__:
        raise ValueError('Keep native verification enabled')
    if len(sys.argv)>1:
        worker(sys.argv[1])
    else:
        main()
