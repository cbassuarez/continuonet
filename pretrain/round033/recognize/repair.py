"""The repair is a replay of an exposed panel. Compare it against all frozen deliveries."""
from collections import Counter
from pathlib import Path
import json
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from contextlib import nullcontext
import run
from compare import digest,load

FIRST='bfdbf60bbf7b-dance'
SECOND='646faf48671a-dance'

def files(name):
    folder=HERE.parents[2]/'local/round033'/('player-'+name[:12])
    return json.loads((folder/'r033/manifest.json').read_bytes())['files']

def main():
    first,before=load(FIRST)
    second,after=load(SECOND)
    for k in ('panel','plan','replay','scorer','dance'):
        assert first['pins'][k]==second['pins'][k]
    a,b=files(FIRST),files(SECOND)
    changed=sorted(k for k in set(a)|set(b) if a.get(k)!=b.get(k))
    assert changed==['r033/commit33.py','voice15.py']
    counts=Counter()
    changes=[]
    restored=[]
    run.init(HERE.parents[2]/'local/round033'/('player-'+SECOND[:12]))
    for old,new in zip(before,after,strict=True):
        for key in ('common','clock','line','input'):
            assert old[key]==new[key]
        q=new['common']
        for kind in ('rows','checks'):
            assert old[kind].keys()==new[kind].keys()
            for style,r in old[kind].items():
                x=new[kind][style]
                label=dict(line=new['line'],clock=new['clock'],seed=q['seed'],
                           instrument=q['instrument'],meter=q['meter'],style=style)
                if 'declined' in r:
                    counts['declined_initial']+=1
                    if 'declined' in x:
                        counts['declined_both']+=1
                        continue
                    with run.fixed(9) if new['clock']=='fixed' else nullcontext():
                        p=run.reader.chains(**q,style=style)
                    assert run.digest(run.reader.verified24(p))==x['midi']
                    notes=[n for n in x['notes'] if n[3]==2 and n[2]==71 and 11520<=n[0]<14400]
                    sign=p['voicelines'][4].get('close07',{}).get('result')
                    restored.append(dict(label,midi=x['midi'],b4=notes,slot4_sign=sign,signs=p['mr09']['signs']))
                    continue
                counts[kind+'_initially_accepted']+=1
                if r!=x:
                    changes.append(dict(label,fields=[k for k in r if r[k]!=x.get(k)]))
                else:
                    counts[kind+'_identical']+=1
        if new['checks']:
            # Both replay processes repeated the first arm and asserted identity at capture.
            counts['repeat_pairs']+=1
    names=[json.loads((HERE/(n+'-aliases.json')).read_bytes())['active'] for n in (FIRST,SECOND)]
    report=dict(pins=[first['pins']['observations'],second['pins']['observations']],
                script=digest(Path(__file__)),changed_files=changed,counts=counts,restored=restored,
                alias_strata_identical=names[0]==names[1],changed_deliveries=changes)
    path=HERE/'repair.json'
    path.write_text(json.dumps(report,sort_keys=True,indent=1)+'\n')
    print(path,dict(counts),len(changes),'changes',len(restored),'restored')
    assert not changes and not second['failures'] and names[0]==names[1]
    assert len(restored)==4
    assert all(r['slot4_sign']!='played' and r['b4'] for r in restored)

if __name__=='__main__':
    main()
