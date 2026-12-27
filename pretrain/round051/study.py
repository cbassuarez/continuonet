"""Keep every ordinary draw, replay changed readings against identical activity controls."""
import json,os,sys
from pathlib import Path
from collections import Counter
from unittest.mock import patch
from hashlib import sha256
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D))
from panel import cases
def save(path,obj):path.write_text(json.dumps(obj,indent=1)+'\n')

def run(root,part):
    sys.path.insert(0,str(root))
    os.chdir(root)
    import reader,keyaudit,substitution15
    from r042 import memory42 as m
    from r029 import join29
    from r051 import ground51
    with (L/f'study-{part}.jsonl').open('w') as fp:
        for i,(n,cfg) in enumerate(cases()):
            if i%3!=part:continue
            row=dict(n=n,seed=cfg['seed'],job=i)
            try:p=reader.chains(**cfg)
            except ValueError as ex:
                row.update(error=str(ex))
            else:
                raw=reader.verified51(p)
                assert keyaudit.scan(*keyaudit.decode(raw))['passed']
                assert substitution15.verify(*keyaudit.decode(raw),p['fingering']['assignments'])
                trace=p['round024']
                log=trace.get('memory42',{})
                sites=log.get('offers',[])
                assert all(s['kind']=='ground51' and s['lag']==n and s['depth']>=8 and
                           n<=s['event']<2*n for s in sites)
                row.update(midi=sha256(raw).hexdigest(),status=log.get('status','no draw'),
                           sites=len(sites),changed=sum(s['choice']!=s['baseline'] for s in sites),
                           attempts=log.get('attempts',[]))
                if log.get('status')=='accepted':
                    j=log['event']
                    row.update(event=j,before=log['before'],after=log['after'],activity=log['activity'])
                    def render():
                        q=reader.chains(**cfg)
                        data=reader.verified51(q)
                        dec=keyaudit.decode(data)
                        assert keyaudit.scan(*dec)['passed']
                        assert substitution15.verify(*dec,q['fingering']['assignments'])
                        return dict(midi=sha256(data).hexdigest(),played=m.witness(q,dec,j)[1],
                                    choice=q['round024']['memory42'].get('event'))
                    with patch.object(ground51,'match',return_value=None):
                        row['without']=render()
                    assert row['without']['midi']==log['reference'] and row['without']['played']==log['before']
                    assert row['midi']!=log['reference'] and log['after']!=log['before']
                    for mode in ('recent','prior-muted','cue-muted','timing'):
                        with patch.object(m,'correction',lambda xs,k:m.net.score(xs,k,mode)):
                            row[mode]=render()
                    row['log']=log
                    print('played',cfg['seed'],j,log['before'],log['after'],flush=True)
            fp.write(json.dumps(row)+'\n')
            fp.flush()

def collect():
    allrows=sorted((json.loads(l) for p in range(3) for l in (L/f'study-{p}.jsonl').read_text().splitlines()),key=lambda r:r['job'])
    assert len(allrows)==512 and [r['seed'] for r in allrows]==[c['seed'] for _,c in cases()]
    summary={}
    for n in sorted({r['n'] for r in allrows}|{0}):
        rows=[r for r in allrows if not n or n==r['n']]
        sel=[r for r in rows if r.get('status')=='accepted']
        summary[n]=dict(requests=len(rows),played=sum('midi' in r for r in rows),
          offered=sum(bool(r.get('sites')) for r in rows),sites=sum(r.get('sites',0) for r in rows),
          flips=sum(r.get('changed',0) for r in rows),accepted=len(sel),
          refused=Counter(s['reason'] for r in rows for s in r.get('attempts',[]) if 'reason' in s),
          same_target={m:sum(r[m]['played']==r['after'] for r in sel) for m in ('recent','timing','prior-muted','cue-muted')})
    print(summary[0])
    save(D/'results.json',dict(summary=summary,rows=allrows))
if __name__=='__main__':
    if len(sys.argv)>1:run(Path(sys.argv[1]).resolve(),int(sys.argv[2]))
    else:collect()
