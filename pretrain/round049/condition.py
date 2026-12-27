"""Independent timing draws on successive events, with mass removed on the first legal event."""
from pathlib import Path
from unittest.mock import patch
from collections import Counter
import os,json,sys
import numpy as np
D=Path(__file__).resolve().parent

def main(player):
    data=json.loads((D/'sweep.json').read_bytes())
    cases=json.loads((D.parent/'round030/cues/frozen.json').read_bytes())['cases']
    os.chdir(player)
    sys.path.insert(0,str(player))
    import reader
    from r024.strokes import strokes24 as strokes
    from r048 import upper48
    from r049 import rise49
    from r042 import memory42
    cells=rise49.fitted()
    # Represent the same weighted pair of marginals on all 144 combinations.
    def pair(i,j):
        _,a,r=cells[i]
        _,b,s=cells[j]
        u,v=a*r,b*(1-s)
        return dict(width=u+v,ratio=u/(u+v),cell=12*i+j,draw=.5)
    totals={}
    records=[]
    for row in data['rows']:
        cfg=cases[row['id']]['cfg']
        p=reader.chains(**cfg)
        assert p['round024']['sha256']==row['source']
        blocked=memory42.protected(p)
        r=dict(id=row['id'],events=[])
        records.append(r)
        for i,s in enumerate(p['structure']):
            j=s['event']
            if j in blocked:continue
            try:
                fresh,held=strokes._group(p,i,'rise')
            except strokes.Decline:continue
            if fresh[0]['on']!=min(n['on'] for n in fresh):continue
            results=[]
            for k in range(144):
                a,b=divmod(k,12)
                hand=pair(a,b)
                with patch.object(rise49,'choose',return_value=hand):
                    q=upper48.offer(p,dict(mode='rise',event=j),None,None)
                log=q['strokes24']
                assert log['reference']==row['source']
                if log['applied']:
                    assert log['change']['event']==j
                    results.append(log['change']['observed']['gaps_ms'])
                else:results.append(None)
            r['events'].append(dict(event=j,outcomes=results))
            print(row['id'],j,sum(bool(x) for x in results),flush=True)
            if all(results):break
        for k,item in enumerate(row['cells']):
            legal=next((e for e in r['events'] if e['outcomes'][13*k]),None)
            if legal is None:assert 'event' not in item
            else:assert (legal['event'],legal['outcomes'][13*k])==(item['event'],item['gaps'])
    (D/'sites.json').write_text(json.dumps(dict(archive=data['archive'],records=records),separators=(',',':'))+'\n')

if __name__=='__main__':main(Path(sys.argv[1]).resolve())
