"""Summarize the frozen screen without invoking the model again."""
from collections import Counter
from pathlib import Path
import json
D=Path(__file__).resolve().parent
read=lambda s:json.loads((D/s).read_bytes())
panel=read('panel.json')
rows=read('results.json')['jobs']
assert len(panel)==len(rows)==32 and all(item['id']==row['id']==i for i,(item,row) in enumerate(zip(panel,rows)))
def summarize(ids):
    tally=Counter()
    faults=Counter()
    for i in ids:
        r=rows[i]
        a,b=r['ordinary'],r['requested']
        tally['jobs']+=1
        for arm,s in [('plain',a),('answer',b)]:
            tally[arm+'_refused']+='refusal' in s
            if 'refusal' in s:continue
            tally[arm+'_missing']+=len(s['missing'])
            tally[arm+'_unresolved']+=s['unresolved']
            tally[arm+'_faulty_positions']+=sum(bool(t['faults']) for t in s['positions'])
        if 'refusal' in a or 'refusal' in b:continue
        for t in a['positions']:
            faults.update(t['faults'])
            tally['positions']+=1
            tally['exact_root_across']+=t['crossing']==1
            tally['approach_overlap80']+=t['approach'][1]>=80
            tally['arrival_overlap80']+=t['landing'][1]>=80
            tally['full_early_landing']+=t['landing'][0]
        x=a['positions'][0]
        tally['first_approach_active']+=bool(x['approach_activity'])
        tally['first_landing_active']+=bool(x['arrival_activity'])
        tally[b['status']]+=1
        tally['midi_changes']+=a['midi']!=b['midi']
        d=r['diff']
        tally['outside']+=bool(d['outside'])
        tally['earlier']+=bool(d['earlier'])
        tally['mismatch']+=not d['passed']
        if b['status']=='played':
            tally['clean_additions']+=d['passed']
            tally['changed_existing']+=bool(x['arrival_activity'])
            tally['role_'+str(b['route']['role'])]+=1
    return dict(tally,ordinary_reasons=faults)
groups={name:summarize(ids) for name,ids in [('all',range(32)),('retained',range(24)),('controls',range(24,32))]}
groups['designs']=[summarize(range(i*4,i*4+4)) for i in range(8)]
(D/'summary.json').write_text(json.dumps(groups,indent=1)+'\n')
for label,x in groups.items():
    if label!='designs':print(label,x)
for i,x in enumerate(groups['designs']):
    print(i,[x.get(k,0) for k in ('plain_refused','first_approach_active','first_landing_active','clean_additions','plain_faulty_positions','plain_unresolved','mismatch')])
