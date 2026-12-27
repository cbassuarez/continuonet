"""Same-host comparison. Weight declines with their observed gaps, never discard them."""
from pathlib import Path
import sys,os,json
from unittest.mock import patch
import numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from screen import prompts
def capture(player):
    data=json.loads((D/'screen.json').read_bytes())
    os.chdir(player)
    sys.path.insert(0,str(player))
    import reader,keyaudit
    from r049 import rise49
    from r048 import upper48
    from r042 import memory42
    from r024.strokes import strokes24
    rows=[]
    for r,(name,cfg) in zip(data,prompts(),strict=True):
        assert name==r['id']
        hosts=[e for e in r['events'] if e['kind']=='up' and 'stop' not in e]
        if not hosts:continue
        first=hosts[0]
        j=first['event']
        p=reader.chains(**cfg)
        assert p['round024']['sha256']==r['sha']
        base=memory42.observations(p,keyaudit.decode(reader.verified51(p)))
        pick=rise49.choose('rise',p['seed'],j)['cell']
        row=dict(id=name,seed=p['seed'],event=j,before=first['gaps'],selected=pick,cells=[])
        rows.append(row)
        for i,(mass,width,ratio) in enumerate(rise49.fitted()):
            law=dict(width=width,ratio=ratio,cell=i,draw=.5)
            with patch.object(rise49,'choose',return_value=law):
                q=upper48.offer(p,dict(mode='rise',event=j),None,None)
            log=q['strokes24']
            after=memory42.observations(q,keyaudit.decode(reader.verified51(q)))
            out=dict(mass=mass,changed=base!=after)
            if log['applied']:
                obs=log['change']['observed']
                out.update(gaps=obs['gaps_ms'],shifts=obs['first_attack_shifts_ms'])
                assert min(out['gaps'])>=8 and sum(out['gaps'])>=48 and not out['shifts'][0]
            else:out['reason']=log['declines'][0]['reason']
            row['cells'].append(out)
        print(name,j,sum('gaps' in v for v in row['cells']),row['cells'][pick].get('gaps'),flush=True)
    (D/'cells.json').write_text(json.dumps(rows,indent=1)+'\n')

def compare():
    sys.path.insert(0,str(D.parent/'round048/roll'))
    import learn
    observed=learn.prepare(learn.events(),True)
    rows=json.loads((D/'cells.json').read_bytes())
    def distribution(data,mode):
        law=[]
        for r in data:
            orig=r['before']
            draw=r['cells'][r['selected']]
            full=mode.startswith('all')
            for cell in r['cells']:
                v=cell if mode.startswith(('weighted','all')) else draw
                outcome=(v.get('gaps') if mode!='original' and (full or not v['changed']) else None) or orig
                a,b=outcome
                law.append((cell['mass']/len(data),(a+b)/1000,a/(a+b)))
        return np.array(law)
    summary={}
    for name,subset in [('all',rows),('r030',[r for r in rows if r['id'].startswith('30-')]),
                        ('r051',[r for r in rows if r['id'].startswith('51-')])]:
        scores={}
        for work in (4,5):
            test=[r for r in observed if r['work']==work]
            y=np.array([r['y'] for r in test])
            w=learn.weights(test)
            scores[work]={m:learn.dist(y,w,distribution(subset,m))['gaps_ms']
                       for m in ('original','all weighted','weighted fixed activity','seeded fixed activity')}
        summary[name]=dict(first=len(subset),scores=scores)
        print(name,scores)
    (D/'score.json').write_text(json.dumps(summary,indent=1)+'\n')
if __name__=='__main__':
    if len(sys.argv)>1:capture(Path(sys.argv[1]).resolve())
    else:compare()
