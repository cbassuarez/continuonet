"""A pair of thirds, or four settings, share one seed. Never count them as independent works."""
from collections import Counter,defaultdict
from pathlib import Path
import sys,json
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
import transfer68,contrast68,later68
from capture68 import spec
def compare(data):
    before=data.get('067')
    after=data.get('068')
    counts=defaultdict(Counter)
    pairs=defaultdict(list)
    for (i,arm,job,ref),a,b in zip(data.jobs(),before,after,strict=True):
        qual='v'if ref['third']=='853'else'V'
        assert (i,arm)==(a['i'],a['arm'])==(b['i'],b['arm'])
        if 'error'in a or 'error'in b:
            counts['all']['refused']+=1
            assert a==b
            continue
        assert a['support']==b['support']
        if ref['figure']=='763':
            ((k,(third,low,high)),)=a['support'].items()
            assert third==qual
            counts['support'].update(calls=1,approach=int(low>=80),arrival=int(high>=80),both=int(min(low,high)>=80))
            if min(low,high)<80:
                counts['supportIssues'][str(i)+'-'+arm]=[third,low,high]
        label=ref['label']
        traces=[z['trace'] for z in (a,b)]
        assert all((m.get('wanted_end')or'plain')==label for m in traces)
        old,new=[(t.get('ending')or{}).get('mode','plain')for t in traces]
        diff=int(new==label)-int(old==label)
        assert diff>=0
        early=label=='combined'
        pairs[arm].append((early,diff,old=='plain'and new!='plain'))
        for k in ['all',qual,ref['figure'],ref['figure']+'-'+qual,'wave'if ref['roll']else'noWave',label]:
            counts[k].update(calls=1,requested=int(label!='plain'),before=int(old!='plain'),
                after=int(new!='plain'),exactBefore=int(old==label and label!='plain'),
                exactAfter=int(new==label and label!='plain'),combined=int(early),
                priorCombined=int(early and old==label),nowCombined=int(early and new==label),
                attempts=int(bool(traces[0].get('wanted_roll'))),roll=int(bool(traces[0].get('roll'))))
    summary=Counter()
    for arm,rows in pairs.items():
        summary['seeds']+=1
        summary['improved']+=any(diff>0 for _,diff,_ in rows)
        summary['newEnding']+=any(gain for _,_,gain in rows)
        summary['combined']+=any(flag for flag,_,_ in rows)
        summary['moreCombined']+=any(flag and diff>0 for flag,diff,_ in rows)
    return dict(calls=counts,seeds=summary)
def run():
    panels={'contrast':contrast68,'later':later68,**{k:transfer68.Panel(k) for k in transfer68.T}}
    observed=set()
    for p in panels.values():
        seeds={arm for i,arm,job,ref in p.jobs()}
        assert len(seeds)==50 and not seeds.intersection(observed)
        observed.update(seeds)
    report={name:compare(p) for name,p in panels.items()}
    total=Counter();seeds=Counter()
    for key,row in report.items():
        s=row['calls']['all']
        print(key,s['before'],s['after'],s['priorCombined'],s['nowCombined'],row['seeds'])
        if key in transfer68.T:
            total.update(s)
            seeds.update(row['seeds'])
    print('transposed',total,seeds)
    result=dict(archive=spec('068')['after_sha256'],panels=report,transposed=total,seeds=seeds)
    (D/'paired.json').write_text(json.dumps(result,indent=1)+'\n')
if __name__=='__main__':run()
