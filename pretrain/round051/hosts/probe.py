"""Observation only. No writes to the sealed player, no replacement gate."""
import hashlib,json,sys,os
from collections import defaultdict
from pathlib import Path
for k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','VECLIB_MAXIMUM_THREADS'):
    os.environ[k]='1'
D=Path(__file__).resolve().parent
PRE=D.parents[1]
OUT=PRE.parent/'local/round051/hosts'
PLAYER=PRE.parent/'local/round050/player-6e58f7de94af'
ZIP='e6a92a90f964bddeca40fd9a7005a5454688708e02c7f2b83783f4bd3ef4d691'
PINS={
 'round030/cues/frozen.json':'2149706f8201cfaa2beb2ef51c0ff062855dda4f83a0bf37280e3f8728254a5e',
 'round038/transfer/panel.json':'022a568308cfe8266fb4b0ac409961d2f38d2479cba5beb4bbfa671d19e644e6',
 'round042/panel.py':'50a15e2efd00ef2cdf6bbde3545ed17b26129a484a4f0fde95e0d1fabc885df3',
 'round048/contact/panel.json':'16c4c012279bf204ed911965fc434f1b99c9b2545b812d9b81fc470351f4e8e7',
 'round050/behavior/wire.json':'ae84c1a8519675a16025c4524cc7d471638f5d296bdd1935aad9ba8e102c3963',
 'round030/power/marginal.py':'f4e66a6ec264d96d6b7a8c0213413c90920b1f23384599c25cc2161939e93571'}
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def dump(x):return json.dumps(x,sort_keys=True,allow_nan=False,default=lambda r:r.tolist())
def begin():
    global reader,keyaudit,memory,echo,measured,net,marginal,panel
    assert __debug__ and sys.dont_write_bytecode and sha(PLAYER.with_suffix('.zip'))==ZIP
    for k,h in PINS.items():assert sha(PRE/k)==h,k
    for k,h in read(PLAYER/'r050/manifest.json')['files'].items():assert sha(PLAYER/k)==h,k
    OUT.mkdir(parents=True,exist_ok=True)
    os.chdir(PLAYER)
    sys.path[:0]=list(map(str,(PLAYER,PRE/'round030/power',PRE/'round042')))
    import reader,keyaudit,marginal,panel
    from r042 import memory42 as memory
    from r025.returns import echo25 as echo
    from r030 import measured30 as measured
    from r027 import memory27 as net
    assert Path(reader.__file__).parent==PLAYER and Path(panel.__file__)==PRE/'round042/panel.py'
def requests():
    for i,r in enumerate(read(PRE/'round050/behavior/wire.json')):
        cfg,b=r['fixed']
        assert cfg==b and cfg['silent']==[]
        yield f'50-{i}',{k:v for k,v in cfg.items() if k not in ('tries','silent')}
    for i,r in enumerate(read(PRE/'round048/contact/panel.json')):
        if 'study' not in r['cfg']:yield f'48-{i}',r['cfg']
    for i,r in enumerate(read(PRE/'round038/transfer/panel.json')):
        yield f'38-{i}',r['cfg']
    for i,(k,cfg) in enumerate(panel.cases()):
        if cfg['seed']%100 in (0,1,2,30,31,32):yield f'42-{i}',cfg
    for i,r in enumerate(read(PRE/'round030/cues/frozen.json')['cases']):
        yield f'30-{i}',dict(r['cfg'],passes=3)

def observe(cfg):
    draws=[]
    bases=[]
    mon=sys.monitoring
    gate=memory.gate.__code__
    candidates=memory.opportunities.__code__
    def see(code,offset):
        ns=sys._getframe(1).f_locals
        if code is candidates:
            bases.append(ns['p'])
            return
        assert code is gate
        player=ns['player']
        i=ns['i']
        e=player.env;s=e.sl[i];j=s.event
        ctx=memory._active.get()
        if not ctx or ctx[2] or not i or not j or not player.pool20 or (
              j>=e.n*e.cycles or len(e.parts[j])!=1 or s.d not in echo._LENGTHS or not echo._free(player,i)):
            return
        draws.append((player.log[-1],i,j,ns['logits'].tolist(),ns['noise'].tolist()))
    space=4
    mon.use_tool_id(space,'hosts')
    try:
        mon.register_callback(space,mon.events.PY_START,see)
        for code in (gate,candidates):mon.set_local_events(space,code,mon.events.PY_START)
        delivered=reader.chains(**cfg)
    finally:
        for code in (gate,candidates):mon.set_local_events(space,code,0)
        mon.register_callback(space,mon.events.PY_START,None)
        mon.free_tool_id(space)
    reader.verified50(delivered)
    assert len(bases)<=1
    p=bases[0] if bases else delivered
    raw=keyaudit.decode(reader.verified50(p))
    status=delivered['round024'].get('memory42',{})
    assert status.get('reference',p['round024']['sha256'])==p['round024']['sha256']
    seen=memory.observations(p,raw)
    prior=measured.checked(measured.state_of(cfg.get('continuation',{}).get('after')))
    logged={d['event']:d for d in status.get('offers',[])}
    blocked=memory.protected(p)
    recorded={id(r):(i,j,z,n) for r,i,j,z,n in draws}
    gates=[]
    lost=[]
    for v in p['voicelines']:
        if id(v) in recorded:
            i,j,z,n=recorded[id(v)]
        else:
            # Some later planners copy the complete reading before changing an
            # unrelated contact. Require the exact saved draw or an identical row.
            matches={(i,j,tuple(z),tuple(n)) for old,i,j,z,n in draws if i==v['slot'] and (
                [a+b for a,b in zip(z,n)]==v['draw42'] if 'draw42' in v else
                len(prior)+j<8 and 'entry14' in v and dump(old)==dump(v))}
            if len(matches)!=1:
                if 'draw42' in v:lost.append(v['slot'])
                continue
            i,j,z,n=matches.pop()
        assert i==v['slot'] and j==p['structure'][i]['event']
        if j>=len(seen):continue
        noisy=[x+y for x,y in zip(z,n)]
        if len(prior)+j>=8:assert noisy==v['draw42']
        if (not seen[j] or i in p['round024']['omit'] or v.get('prior') or blocked.intersection((j-1,j,j+1))):continue
        b=max(range(3),key=noisy.__getitem__)
        if v.get('entry14')!=('free','plain','ornament')[b]:continue
        gates.append(dict(i=i,j=j,logits=z,noise=n,baseline=b))
    assert not lost,('lost',lost,len(draws))
    meter=echo._meter(p,p['meter'])
    written=[[] for _ in p['bass']]
    for s in p['structure']:written[s['event']].append(measured.signature(s,meter))
    written=written[:len(seen)]
    starts=[j for j,s in enumerate(written) if s[0][1]==0]
    cycles=len(p['plans'])
    end=starts[cycles] if len(starts)>cycles else len(written)
    limits=starts[:cycles]+[end]
    return dict(start=starts,end=end,limits=limits,notes=len(raw[0]),raw=len(draws),gates=gates,prior=prior,
        offers=list(logged.values()),seen=seen,written=written,protected=sorted(blocked),source=p['round024']['sha256'],
        delivered=delivered['round024']['sha256'],native=status.get('status')),delivered

if __name__=='__main__':
    begin()
    for i,(label,cfg) in enumerate(requests()):
        if len(sys.argv)>1 and i<int(sys.argv[1]):continue
        try:record,_=observe(cfg)
        except reader.NoReading as e:record=dict(error=str(e)[:480])
        (OUT/(label+'.json')).write_text(dump(dict(record,id=label,cfg=cfg))+'\n')
        if i%30==0 or 'error' in record:
            print(label,len(record.get('gates',[])),record.get('error','')[:100],flush=True)
