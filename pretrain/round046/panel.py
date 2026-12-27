"""Complete-score comparison across five earlier exercises sets. Retain all negative cases."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
from hashlib import sha256
import sys,json
D=Path(__file__).resolve().parent
L=D.parents[1]/'local/round046'
sys.path.insert(0,str(D.parent/'round042'))
from runner import init,cases
def sha(data):return sha256(data).hexdigest()
def load(path):return json.loads(path.read_bytes())
def panel():
    for group in (40,45,44,43,42):
        if group==42:
            for i,(_,cfg) in enumerate(cases()):yield (42,i,cfg)
        else:
            directory='unseen' if group==44 else 'transfer'
            jobs=load(D.parent/('round0'+str(group))/directory/'panel.json')
            for i,row in enumerate(jobs):yield (group,i,row['cfg'])
def jobs():
    early={(40,i) for i in (10,14,41,44,47,77,120,124)}|{(45,i) for i in (8,22,64)}
    return sorted(panel(),key=lambda item:item[:2] not in early)
def once(job):
    import reader,keyaudit,substitution15,mr09
    from r024.ledger24 import fingerprint
    from r029 import join29
    from r024.physical.physical24 import analyze
    group,i,cfg=job
    p=reader.chains(**cfg)
    trace=p['round024']
    data=reader.verified45(p)
    raw=keyaudit.decode(data)
    notes,tempo,ppq=raw
    hands=p['fingering']['assignments']
    assert ppq==960 and substitution15.verify(*raw,hands) and keyaudit.scan(*raw)['passed']
    assert mr09.verify(p,raw)==p['mr09']['joined']
    stats=analyze(p,raw)['summary']
    assert not stats['missing'] and not stats['unresolved_exact']
    assert not p['counterpoint']['parallels'] and not p['counterpoint']['unprepared']
    expected=cfg['passes'] if group!=42 or cfg['key'] in ('Cm','Dm') else 0
    sites=join29.sevenths(p,None)
    assert len(sites)==expected
    errors=[]
    for slot,row in sites.items():
        try:join29.complete(p,{slot:row},hands)
        except (AssertionError,ValueError) as exc:errors.append([slot,str(exc)])
    hits={(a,m) for a,b,m,h in notes if h==2}
    lifts={(b,m) for a,b,m,h in notes if h==2}
    binds=[];bad=[];marks=[];silent=[]
    s=p['structure']
    for j,row in enumerate(p['voicelines']):
        if not row.get('prior'):continue
        r,m=row['prior']
        at=round(960*s[j]['t'])
        ok=(at,m) in hits and r<len(s[j]['voicing']) and s[j]['voicing'][r]==m
        (binds if ok else bad).append((j,r,m,at))
    for c in p['cadential']['cadences']:
        x,y=c['approach'],c['arrival']
        at=round(960*s[y]['t'])
        for role,r,m,n in c['motions']:
            ok=(at,m) in lifts and (at,n) in hits and s[x]['voicing'][r]==m and s[y]['voicing'][r]==n
            (marks if ok else silent).append((x,y,role,r,m,n,at))
    record=trace.get('rehearsal43',{})
    return dict(group=group,index=i,seed=p['seed'],midi=sha(data),hands=fingerprint(hands),
                lower=fingerprint([r for r in hands if r['track']!=2]),clock=fingerprint(tempo),
                registration=fingerprint(p['registration']),score=fingerprint(s),joins=len(sites),errors=errors,
                binds=len(binds),bad=bad,marks=marks,silent=silent,upper=sum(r['track']==2 for r in hands),
                mode=record.get('mode'),revised=record.get('lead46',False),turn=trace.get('turn45'),
                omit=trace['omit'])
def file(player):return L/(player.name+'.jsonl')
def run(player):
    with ProcessPoolExecutor(max_workers=2,initializer=init,initargs=(player,)) as pool:
        with file(player).open('w') as f:
            for row in pool.map(once,jobs()):print(json.dumps(row,default=lambda x:x.item()),file=f,flush=True)

def summarize(player):
    a=Path('player-6dd3c984d187')
    def rows(src):return list(map(json.loads,file(src).read_text().splitlines()))
    old,new=rows(a),rows(player)
    out=dict(archive=sha(player.with_suffix('.zip').read_bytes()),inputs=sha(json.dumps(jobs()).encode()),
             ledgers={p.name:sha(file(p).read_bytes()) for p in [a,player]},panels={},changed=[],remaining=[])
    for n in (40,42,43,44,45):
        def count(rows):
            r=[t for t in rows if t['group']==n]
            return dict(n=len(r),joins=sum(x['joins'] for x in r),miss=sum(len(x['errors']) for x in r),
                complete=sum(not x['errors'] for x in r),bound=sum(x['binds'] for x in r),wrong=sum(len(x['bad']) for x in r),
                marks=sum(len(x['marks']) for x in r),silent=sum(len(x['silent']) for x in r),turns=sum(bool(x['turn']) for x in r),
                upper=sum(x['upper'] for x in r),retry=sum(x['revised'] for x in r))
        out['panels'][str(n)]={'before':count(old),'after':count(new),'differences':Counter()}
    for (group,i,cfg),x,y in zip(jobs(),old,new,strict=True):
        assert x['group']==y['group']==group and x['index']==y['index']==i and x['seed']==y['seed']==cfg['seed']
        if y['errors'] or y['bad'] or y['silent']:out['remaining'].append(dict(group=group,index=i,errors=y['errors'],bad=y['bad'],silent=y['silent']))
        if x==y:continue
        diff=out['panels'][str(group)]['differences']
        diff.update(k for k in y if x[k]!=y[k])
        diff['n']+=1
        lost=[r for r in x['marks'] if r not in y['marks']]
        out['changed'].append(dict(group=group,index=i,lost=lost,prior=x,after=y))
    (D/'results.json').write_text(json.dumps(out,indent=1)+'\n')
    print([(v['group'],v['index'],len(v['lost'])) for v in out['changed']])
if __name__=='__main__':
    player=Path(sys.argv[1]).resolve()
    (run if len(sys.argv)==2 else summarize)(player)
