"""Check all 512 R051 jobs, including the nine subsequent R052 timing changes."""
from pathlib import Path
import os,sys,json
from hashlib import sha256
D=Path(__file__).resolve().parent
P=D.parent
L=P.parent/'local/round053'
sys.path.insert(0,str(P/'round051'))
from panel import cases
read=lambda p:json.loads(p.read_bytes())
def run(player,k):
    os.chdir(player)
    sys.path.insert(0,str(player))
    import reader
    baseline=read(P/'round051/results.json')['rows']
    change={int(r['id'][3:]):r for r in read(P/'round052/actual.json')['measured'] if r['id'].startswith('51-')}
    with (L/f'replay{k}.jsonl').open('w') as out:
        for i,((n,cfg),old) in enumerate(zip(cases(),baseline,strict=True)):
            if i%2!=k:continue
            p=reader.chains(**cfg)
            data=reader.verified53(p)
            trace=p['round024']
            m=trace.get('memory42',{})
            assert old['seed']==p['seed'] and old['status']==m.get('status','no draw')
            expected=change.get(i,{}).get('target',old['midi'])
            assert expected==sha256(data).hexdigest(),i
            assert len(m.get('offers',()))==old['sites'] and m.get('event')==old.get('event'),i
            assert bool(p.get('strokes24',{}).get('automatic52'))==(i in change)
            print(json.dumps(dict(i=i,midi=expected,status=old['status'],sites=old['sites'],timed=i in change)),file=out,flush=True)
def collect():
    rows=sorted((json.loads(x) for k in range(2) for x in (L/f'replay{k}.jsonl').read_text().splitlines()),key=lambda r:r['i'])
    assert [r['i'] for r in rows]==list(range(512))
    r=dict(total=len(rows),accepted=sum(x['status']=='accepted' for x in rows),sites=sum(x['sites'] for x in rows),
           timed=sum(x['timed'] for x in rows),digest=sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest())
    print(r)
    (D/'replay.json').write_text(json.dumps(r,indent=1)+'\n')
if __name__=='__main__':
    if len(sys.argv)>1:run(Path(sys.argv[1]).resolve(),int(sys.argv[2]))
    else:collect()
