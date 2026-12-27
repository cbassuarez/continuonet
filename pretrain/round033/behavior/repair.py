"""Replay the 12 stock MR09 refusals in both R033 packages, separate from the new grids."""
from pathlib import Path
from hashlib import sha256
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import stock,sealed


def main():
    pin=sealed.start()
    import reader,mr09,keyaudit,substitution15
    prior=json.loads((stock.HERE/'results.json').read_text())['native']['declined']
    result=[]
    for r in prior:
        assert r['reason']==['MR09 committed motions']
        grid={33007:'long',33006:'quarter'}[r['seed']]
        cfg=stock.config(grid,r['meter'],r['seed'],style=r['style'])
        detail=dict(grid=grid,meter=r['meter'],seed=r['seed'],style=r['style'])
        try:
            p=reader.chains(**cfg)
        except reader.NoReading as err:
            result.append(dict(detail,decline=[q.get('stage') for q in err.args[1]]))
            continue
        data=reader.verified33(p)
        notes,tempo,ppq=keyaudit.decode(data)
        assert keyaudit.scan(notes,tempo,ppq)['passed']
        assert substitution15.verify(notes,tempo,ppq,p['fingering']['assignments'])
        mr09.verify(p,(notes,tempo,ppq))
        right={(t,m):u for t,u,m,h in notes if h==2}
        protected=[r['close07'] for r in p['voicelines'] if r.get('close07',{}).get('result')=='played']
        residual=[right[q['onsets'][-1],q['keys'][-1]]-q['end'] for q in protected]
        assert all(q>=0 for q in residual)
        result.append(dict(detail,digest=sha256(data).hexdigest(),end_margin_ticks=residual))
    print(sealed.TAG,len(result),sum('decline'in r for r in result),'declines')
    (stock.HERE/('repair-'+sealed.TAG+'.json')).write_text(stock.serial(dict(checkpoint=pin,rows=result),1)+'\n')


if __name__=='__main__':
    main()
