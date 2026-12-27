"""Secondary descriptive comparison of resulting route choices under stable tie breaking."""
from collections import Counter
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from validate import HERE,LOCAL,digest,checked,outcome,save


def main():
    rank=json.loads(checked(HERE/'ranking.json','29ccef414fbc9d6675e5317ca7822cd902590e2763bfd175cac4c8d76c6f027d'))
    sites=json.loads(checked(LOCAL/'predictions.json',rank['pins']['predictions']))['sites']
    byte=outcome(sites,'byte')
    reports={}
    for name in ('original','free','float'):
        changes=[]
        hits=[]
        for meta,a,b in zip(sites,outcome(sites,name),byte,strict=True):
            assert (a['chosen'] is None)==(b['chosen'] is None)
            if a['first_hit']!=b['first_hit']:
                hits.append(dict(index=a['index'],slot=a['slot'],gained=b['first_hit']))
            if a['chosen']!=b['chosen']:
                assert a['midi']!=b['midi']
                changes.append(dict(index=a['index'],slot=a['slot'],before=a['chosen'],after=b['chosen']))
        reports[name]=dict(first=hits,changed=changes,
                 host=Counter(str((r['before'][0],r['after'][0])) for r in changes),
                 direction=Counter(str((r['before'][1],r['after'][1])) for r in changes))
    save(HERE/'choices.json',dict(ranking=digest((HERE/'ranking.json').read_bytes()),
         script=digest(Path(__file__).read_bytes()),comparisons=reports))


if __name__=='__main__':
    main()
