"""Post hoc finger-order sensitivity of the frozen auxiliary witnesses."""
from pathlib import Path
from hashlib import sha256
import json

HERE=Path(__file__).resolve().parent
report=json.loads((HERE/'results.json').read_bytes())
records=json.loads((HERE.parents[2]/'local/round037/settled/trials.json').read_bytes())
rows=records['rows']
assert sha256(json.dumps(rows,sort_keys=True,allow_nan=False).encode()).hexdigest()==report['trials']


def adjacent(a):
    f,g=a['fingers']
    pitches=[x[2] for x in a['notes']]
    assert pitches[0]==pitches[-1] and (pitches[1]-pitches[0])*a['sign'] in (1,2)
    return g-f==a['sign']


def count(rows):
    def choices(r):
        return [a for a in r['attempts'] if 'midi' in a]
    routes=[a for r in rows for a in choices(r)]
    keep=[r for r in rows if any(adjacent(a) for a in choices(r))]
    first=[r['attempts'][r['selected']] for r in rows if 'selected' in r]
    return dict(total=len(rows),first=len(first),first_adjacent=sum(map(adjacent,first)),
        any_adjacent=len(keep),requests_with_any=len({(r['panel'],r['index']) for r in keep}),
        routes=len(routes),adjacent_routes=sum(map(adjacent,routes)))


out={'trials':report['trials'],'all':count(rows)}
for name in ('panel','prior','degree','instrument'):
    out[name]={str(v): count([r for r in rows if r[name]==v]) for v in sorted({r[name] for r in rows})}
assert out['all']['first']==report['overall']['feasible']
print(out['all'])
(HERE/'directions.json').write_text(json.dumps(out,indent=1)+'\n')
