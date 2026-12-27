"""Natural endings, prepared endings and returns from all three exposed panels."""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
from collections import Counter
import sys,os,json
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
WORK=ROOT/'local/round039'
PLAYERS=[ROOT/'local/round038/player-16c2763d2d43', WORK/'player-4229d35dfbfe']
SOURCES=['round028/frozen.json','round035/transfer/panel.json','round038/transfer/panel.json']
def read(f):return json.loads(f.read_bytes())
def digest(f):return sha256(f.read_bytes()).hexdigest()

def init(player):
    sys.path.insert(0,str(player))
    os.chdir(player)
    import reader
    assert Path(reader.__file__).parent==player

def run(task):
    import reader,substitution15,keyaudit
    from r024.ledger24 import fingerprint
    panel,j,job=task
    cfg=job['cfg']
    p=reader.chains(**cfg)
    raw=reader.verified38(p)
    decoded=keys,tempo,ppq=keyaudit.decode(raw)
    assignments=p['fingering']['assignments']
    assert ppq==960 and keyaudit.scan(*decoded)['passed'] and substitution15.verify(*decoded,assignments)
    assert p['seed']==cfg['seed']
    state=p['round024']
    extension=state.get('ground28',{}).get('continued39')
    n=len(cfg['text'].replace('|',' ').split())
    root=('C D EF G A B'.index(cfg['key'][0])+cfg['key'].count('#')-cfg['key'].count('b')+7)%12
    third=4 if job['degree']=='V' else 3
    joins=[]
    for k in range(cfg['passes']):
        i=(k+1)*n-2
        src,dst=p['structure'][i:i+2]
        t,u,v=[round(x*960) for x in (src['t'],dst['t'],dst['t']+dst['d'])]
        assert dst['b']%12==root and src['b']==dst['b']+1
        assert any(a==u and m==dst['b'] and h==0 for a,b,m,h in keys)
        assert dst['degrees'][3]==(root+third)%12
        path=[(m,m+{0:0,5:third-5,10:-3}[(m-root)%12]) for m in src['voicing']]
        scores=[]
        probe=u+(v-u)//5
        active={(m-root)%12 for a,b,m,h in keys if h==2 and a<=probe<b}
        if third not in active or 7-third in active:scores.append('third')
        if [y for x,y in path]!=list(dst['voicing']):scores.append('ranks')
        def enough(m,r,s):
            return 5*sum(max(0,min(s,b)-max(r,a)) for a,b,q,h in keys if q==m and h==2)>=s-r
        for x,y in path:
            if x==y:
                if not any(m==x and h==2 and a<u<b for a,b,m,h in keys):scores.append('tie')
            elif not enough(x,t,u) or not enough(y,u,v):scores.append('coverage')
        joins.append(dict(slot=i+1,issues=scores))
    def fixed(s):return fingerprint([v for v in assignments if s(v)])
    return dict(panel=panel,index=j,joins=joins,correct=sum(not r['issues'] for r in joins),
                clean=all(not r['issues'] for r in joins),midi=sha256(raw).hexdigest(),fingers=fingerprint(assignments),
                left=fixed(lambda r:r['track']!=2),clock=fingerprint(tempo),score=fingerprint([p[k] for k in
                ('bass','key','seed','instrument','registration','meter','expanded')]),hold=extension)

def main():
    tasks=[]
    for name in SOURCES:
        book=read(HERE.parent/name)
        if type(book)==dict:book=book['test']
        tasks+=[(name[:8],j,q) for j,q in enumerate(book)]
    assert len(tasks)==288
    rows=[]
    script=digest(Path(__file__))
    req={f:digest(HERE.parent/f) for f in SOURCES}
    for player in PLAYERS:
        folder=WORK/player.name
        version=player.parent.name[-3:]
        manifest=read(player/('r'+version)/'manifest.json')
        assert all(digest(player/k)==v for k,v in manifest['files'].items())
        out=WORK/('replay-'+player.name+'.json')
        pins=dict(script=script,panel=req,archive=digest(player.with_suffix('.zip')))
        if not out.exists():
            with ProcessPoolExecutor(max_workers=4,initializer=init,initargs=(player,)) as pool:
                results=[]
                for r in pool.map(run,tasks):
                    results.append(r)
                    if len(results)%32==0: print(player.name,len(results),flush=True)
            out.write_text(json.dumps(dict(pins=pins,rows=results))+'\n')
        evidence=read(out)
        assert evidence['pins']==pins
        rows.append(evidence['rows'])
    summary={k[:8]:Counter() for k in SOURCES}
    changed=[]
    pilot=read(HERE/'pilot.json')['results']
    for (panel,j,job),a,b in zip(tasks,*rows,strict=True):
        stats=summary[panel]
        assert a['panel']==b['panel']==panel and a['index']==b['index']==j
        assert a['hold'] is None
        stats.update(dict(requests=1,joins=len(a['joins']),ordinary=a['correct'],trial=b['correct'],
                      complete_before=int(a['clean']),complete_after=int(b['clean'])))
        if panel=='round038' and str(j) in pilot:assert b['midi']==pilot[str(j)]['midi']
        if a==b:continue
        assert not a['clean'] and b['hold'] and b['clean']
        assert a['midi']!=b['midi'] and all(a[k]==b[k] for k in ('clock','left','score'))
        changed.append(dict(panel=panel,index=j,design=job['design'],degree=job['degree'],hold=b['hold'],midi=b['midi']))
    result=dict(script=script,panel=req,pins={p.name:digest(WORK/('replay-'+p.name+'.json')) for p in PLAYERS},
                summary=summary,changed=changed)
    (HERE/'replay.json').write_text(json.dumps(result,indent=1)+'\n')
    print(summary)
if __name__=='__main__':main()
