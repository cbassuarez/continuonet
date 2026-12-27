"""Post hoc R043 isolation on the six changed calls after the primary results were sealed."""
from pathlib import Path
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from run import HERE,LOCAL,DATA,check,sha,init,once,jobs,ARCHIVES,encode
from results import read
import audit,collateral,compare

PRIMARY='27bad98ad660068ab6e8a396de8a64512e5cd5c8265f9b2021711a024579fc14'
PLAYER=LOCAL/'round043/player-5e8929a885f9'
ARCHIVE='00d7deb5434984e56b45cce8a995bfe560262829328411f35e4340a35c94683e'


def main():
    result=json.loads(check(HERE/'results.json',PRIMARY))
    changed=[r['index'] for r in result['details']]
    assert changed==[4,5,6,7,24,25]
    cases=jobs()
    (baseline,a,ha),(_,c,hc)=[read(rel) for rel in ARCHIVES]
    assert result['pins']['captures']==[ha,hc]
    check(PLAYER.with_suffix('.zip'),ARCHIVE)
    init(PLAYER)
    items=[]
    report=[]
    for i in changed:
        b=json.loads(encode(once(cases[i])))
        items.append(b)
        if b['status']!='played':
            report.append(dict(index=i,status=b['status'],reason=b.get('error',b.get('reason'))))
            continue
        first,mid,final=[collateral.marks(p) for p in (a[i],b,c[i])]
        _,cfg,design=cases[i]
        joins=[audit.join(cfg,design,b,j) for j in design['approaches']]
        missing={m for m in first-mid if m[1]-1 in design['approaches']}
        row=dict(index=i,status='played',midi=b['midi'],same44=compare.same_schedule(b,c[i]),
                 native=b['complete'],joins=[j['ok'] for j in joins],original_marks=sorted(first),
                 lost43=sorted(missing),recovered=sorted(missing&final),incidental43=sorted(mid-first),
                 support80=sum(j['ms80'] for j in joins),right=sum(r['track']==2 for r in b['rows']))
        report.append(row)
        print(i,row,flush=True)
    raw=encode(items)
    path=DATA/'posthoc-r043.json'
    if path.exists():assert path.read_bytes()==raw
    else:path.write_bytes(raw)
    (HERE/'posthoc.json').write_text(json.dumps(dict(primary=PRIMARY,archive=ARCHIVE,capture=sha(raw),
            method=sha(Path(__file__).read_bytes()),rows=report),indent=1)+'\n')


if __name__=='__main__':main()
