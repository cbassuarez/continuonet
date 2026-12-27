"""Confirm portable saved-take generation and hand witnesses independently."""
from collections import Counter
from itertools import combinations
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import emitted as e
import editorial24 as probe


def main():
    e.load()
    import grips04
    original=(e.play.perform,grips04.choose)
    expected=json.loads((HERE/'contrast.json').read_bytes())['manual']
    rows=[]
    for trial in expected:
        e.trim()
        seed=trial['seed']
        arms=probe.triplet(e.reader,seed)
        assert (e.play.perform,grips04.choose)==original
        left={}
        right={}
        fingerings={}
        details={}
        for i,p in arms.items():
            raw=e.reader.verified24(p)
            q=e.reader.performance(p)
            if seed==241401:
                assert raw==(e.OUTPUT/f'matched-pulse{i}.mid').read_bytes()
            assert q['midi']==trial['arms'][str(i)]['sha256']
            left[i]=sorted((n['start'],n['stop'],n['track'],n['pitch'])
                           for n in q['contacts'] if n['hand']=='L')
            right[i]={(n['start'],n['pitch']) for n in q['contacts'] if n['track']==2}
            fingerings[i]=[n for n in p['fingering']['assignments'] if n['hand']=='L']
            free=[n for n in q['contacts'] if n['track']==2 and n['kind'] not in ('place','spread','resolution')]
            assert free and all(n['slot']<24 and n['slot']%3==i-1 for n in free)
            crossed=Counter(n['kind'] for n in q['contacts'] if n['track']==2 and 'ornament' in n['line']['roles']
                            and n['slot'] in p['round024']['omit'])
            details[i]=dict(free_attacks=len(free),free_slots=sorted({n['slot'] for n in free}),
                            other_ornament_roles=crossed,hash=q['midi'])
        assert left[1]==left[2]==left[3]
        first={str(i)+'-'+str(j):min(t for t,k in right[i]^right[j]) for i,j in combinations(arms,2)}
        same=fingerings[1]==fingerings[2]==fingerings[3]
        print(seed,same,first,[d['free_attacks'] for d in details.values()],flush=True)
        rows.append(dict(seed=seed,details=details,first_difference=first,
                         left_count=len(left[1]),same_left_fingers=same))
    (HERE/'editorial.json').write_text(json.dumps(dict(player=e.PIN,examples=rows),indent=2)+'\n')
    print(e.trim())


if __name__=='__main__':
    main()
