"""R030 exposure check and a laboratory sweep over the 12 possible timing outcomes."""
import sys,os,json
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
from collections import Counter
D=Path(__file__).resolve().parent
FROZEN=D.parent/'round030/cues/frozen.json'
SHA='2149706f8201cfaa2beb2ef51c0ff062855dda4f83a0bf37280e3f8728254a5e'

def run(player):
    assert sha256(FROZEN.read_bytes()).hexdigest()==SHA
    rows=json.loads(FROZEN.read_bytes())['cases']
    os.chdir(player)
    sys.path.insert(0,str(player))
    import reader
    from r048 import upper48
    from r049 import rise49
    from r024.strokes import strokes24
    result=dict(panel=SHA,archive=sha256(player.with_suffix('.zip').read_bytes()).hexdigest(),rows=[])
    for i,case in enumerate(rows):
        cfg=case['cfg']
        if cfg['instrument']!='harpsichord':continue
        p=reader.chains(**cfg)
        data=reader.verified49(p)
        row=dict(id=i,design=case['design'],seed=p['seed'],source=p['round024']['sha256'])
        result['rows'].append(row)
        def inspect(q):
            log=q['strokes24']
            assert log['reference']==row['source']
            actual=strokes24.verify(q)
            if not log['applied']:
                assert data==actual and p['fingering']==q['fingering']
                return dict(reasons=Counter(x['reason'] for x in log['declines']))
            ch=log['change']
            obs=ch['observed']
            j=ch['event']
            assert actual!=data and obs['first_attack_shifts_ms'][0]==0
            def same(v):
                a,b=[round(t[1]*960) for t in v['bass'][j:j+2]]
                return sorted((r['end'],r['pitch'],r['hand'],r['track'],r['finger'],
                    str(r.get('transfer')),0 if r['track']==2 and a<=r['tick']<b else r['tick'])
                    for r in v['fingering']['assignments'])
            assert same(p)==same(q) and p['registration']==q['registration']
            return dict(event=j,sha256=log['sha256'],cell=obs['law']['cell'],gaps=obs['gaps_ms'],
                        shifts=obs['first_attack_shifts_ms'],start=obs['cue_ms'])
        for m in ('rise','even'):
            row[m]=inspect(reader.chains(**cfg,stroke=dict(mode=m)))
        # Direct interventions on the timing draw only. Each retains its own first legal host.
        row['cells']=[]
        for index,(_,w,r) in enumerate(rise49.fitted()):
            hand=dict(width=w,ratio=r,cell=index,draw=(index+.5)/12)
            with patch.object(rise49,'choose',return_value=hand):
                v=inspect(upper48.offer(p,dict(mode='rise'),None,None))
            row['cells'].append(v)
        print(i,case['design'],row['rise'].get('event'),row['even'].get('event'),
              sum('event' in r for r in row['cells']),flush=True)
    assert len(result['rows'])==48
    (D/'sweep.json').write_text(json.dumps(result,indent=1)+'\n')

if __name__=='__main__':run(Path(sys.argv[1]).resolve())
