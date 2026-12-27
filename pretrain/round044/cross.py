"""All R042 ordinary jobs plus the earlier 128-case R040 panel. Keep older evidence separate."""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from collections import Counter
from pathlib import Path
import json,sys
D=Path(__file__).resolve().parent
L=D.parents[1]/'local/round044'
sys.path.insert(0,str(D.parent/'round042'))
from runner import init,cases
def load(file):return json.loads(file.read_bytes())
def tasks():
    a=load(D.parent/'round040/transfer/panel.json')
    b=load(L.parent/'round041/transfer/player-724c04d7e33e.json')['results']
    for i,(job,prev) in enumerate(zip(a,b,strict=True)):
        yield (40,i,job['cfg'],prev['midi'],sum(bool(v['faults']) for v in prev['details']))
    x=L.parent/'round043/player-5e8929a885f9.jsonl'
    older={q['seed']:q for q in map(json.loads,x.read_text().splitlines())}
    for i,(_,cfg) in enumerate(cases()):
        r=older[cfg['seed']]
        yield 42,i,cfg,r['digest'],len(r['faults'])

def expected(group,cfg):
    # Every R040 design and only the two retained-seventh lines in the R042 panel.
    return cfg['passes'] if group==40 or cfg['key'] in ('Dm','Cm') else 0

def play(task):
    import reader,keyaudit,substitution15,mr09
    from r029 import join29
    from r044 import back44
    from r024.ledger24 import fingerprint
    group,i,cfg,base,bad=task
    p=reader.chains(**cfg)
    trace=p['round024']
    raw=keyaudit.decode(reader.verified44(p))
    hands=p['fingering']['assignments']
    assert keyaudit.scan(*raw)['passed'] and substitution15.verify(*raw,hands)
    assert mr09.verify(p,raw)==p['mr09']['joined']
    required=join29.sevenths(p,None)
    assert len(required)==expected(group,cfg)
    faults=[]
    for j,site in required.items():
        try:join29.complete(p,{j:site},hands)
        except ValueError as exc:faults.append([j,str(exc)])
    back=trace.get('back44',{})
    if back and not back.get('unresolved'):
        assert not back44.lost(p,set(back['protected']))
    return dict(group=group,index=i,seed=p['seed'],before=base,after=trace['sha256'],hands=fingerprint(hands),
                earlier=bad,joins=len(required),faults=faults,changed=base!=trace['sha256'],
                rehearsal=trace.get('rehearsal43',{}).get('mode'),backward=back,
                figures=len(raw[0]),recovered='return40' in trace)
def result(player):
    name=L/(player.name+'.jsonl')
    v=list(map(json.loads,name.read_text().splitlines()))
    for row,(group,i,cfg,base,bad) in zip(v,tasks(),strict=True):
        assert (row['group'],row['index'],row['seed'])==(group,i,cfg['seed'])
        assert (row['before'],row['earlier'],row['joins'])==(base,bad,expected(group,cfg))
    summary={}
    for panel,n in [(40,128),(42,288)]:
        r=[a for a in v if a['group']==panel]
        assert len(r)==n
        summary[str(panel)]=dict(n=n,notes=sum(t['figures'] for t in r),joins=sum(t['joins'] for t in r),
            faults=sum(len(t['faults']) for t in r),prior_faults=sum(t['earlier'] for t in r),
            complete=sum(not t['faults'] for t in r),prior_complete=sum(not t['earlier'] for t in r),
            changed=sum(t['changed'] for t in r),preserved_good=sum(not t['changed'] and not t['earlier'] for t in r),
            backward=sum(bool(t['backward']) for t in r),recovered=sum(t['recovered'] for t in r),
            modes=Counter(t['rehearsal'] or 'first' for t in r))
    out=dict(summary=summary,archive=sha256(player.with_suffix('.zip').read_bytes()).hexdigest(),
             record=sha256(name.read_bytes()).hexdigest(),changed=[t for t in v if t['changed'] or t['faults'] or t['backward']])
    (D/'cross.json').write_text(json.dumps(out,indent=1)+'\n')
    print(summary)
if __name__=='__main__':
    path=Path(sys.argv[1]).resolve()
    if len(sys.argv)==2:
        with ProcessPoolExecutor(max_workers=3,initializer=init,initargs=(path,)) as pool:
            with (L/(path.name+'.jsonl')).open('w') as out:
                for row in pool.map(play,tasks()):print(json.dumps(row),file=out,flush=True)
    result(path)
