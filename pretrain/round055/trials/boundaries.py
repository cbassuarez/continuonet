"""Include the joins between the 24 incoming plain hands and their actual returns."""
from pathlib import Path
from collections import Counter
import gzip,json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit55 import HERE,OUT,original,physical_crossings,sha

def edges(data):
    prior={(r['index'],r['info']['digest']):r for r in data['rows'] if r['route']=='lead' and r['arm']=='plain'}
    out=[]
    for r in data['rows']:
        if r['route']!='return_' or 'midi' not in r:continue
        q=prior[r['index'],r['info']['before']]
        a,b=q['physical'],r['physical']
        pause=r['info']['pause']
        offset=a['cut']+pause
        assert all(n['end']<=a['cut'] for n in a['rows'])
        rows=a['rows']+[dict(n,tick=n['tick']+offset,end=n['end']+offset) for n in b['rows']]
        tempo=a['tempo']+([[a['cut'],960000]] if pause else [])+[[t+offset,m] for t,m in b['tempo']]
        source=q['structure'][len(q['slots'])-1]
        joined=dict(r,physical=dict(rows=rows,tempo=tempo,cut=offset+b['cut']),
            slots=[dict(q['slots'][-1],b=offset),dict(a=offset,b=offset+r['slots'][0]['b'])],
            structure=[source,r['structure'][0]])
        e,=physical_crossings(joined)
        out.append(dict(e,slot='cut',pause=pause))
    return out

def main():
    stem=Path(sys.argv[1]).name
    records=json.loads(gzip.decompress((OUT/(stem+'.json.gz')).read_bytes()))
    left,right=edges(original()),edges(records)
    assert len(left)==len(right)==24
    b=gzip.compress(json.dumps(dict(old=left,new=right),sort_keys=True).encode(),mtime=0)
    (OUT/(stem+'-stream.json.gz')).write_bytes(b)
    def count(xs):
        return dict(joins=len(xs),held=sum(len(x['held']) for x in xs),pairs=sum(len(x['pairs']) for x in xs),
                    predicates=Counter(k for x in xs for k in x['predicates']),pauses=Counter(x['pause'] for x in xs))
    result=dict(old=count(left),new=count(right),changed=[b['label'] for a,b in zip(left,right) if a!=b],sha256=sha(b))
    (HERE/(stem+'-stream.json')).write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
    print(result)
if __name__=='__main__':main()
