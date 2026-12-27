"""Summarize ordinary sites separately from individual answer requests."""
from pathlib import Path
import json
from collections import Counter
D=Path(__file__).resolve().parent
def summarize(dest=D):
    result=json.loads((dest/'results.json').read_bytes())
    records=result['records']
    allsites=[]
    matched=[]
    decline=[]
    for name,r in records.items():
        for x in [r['ordinary'],r.get('comparison',{})]+r['answers']:
            if x.get('prior_match') is not None:matched.append(x['prior_match'])
            if 'declined' in x:decline.append([name,x['declined']])
        for a,b in zip(r['ordinary'].get('targets',[]),r['answers'],strict=True):
            assert a['slot']==b['slot']
            allsites.append((name,a,b))
    def count(rows):
        tally=Counter()
        for name,t,x in rows:
            tally['targets']+=1
            tally['clean']+=not t['errors']
            for part in ('approach','arrival'):
                y=t[part]
                tally[part+'_active']+=bool(y['ornaments'])
                tally[part+'_exact_20']+=bool(y['exact_20'])
                tally[part+'_80ms']+=y['joint_ms']>=80
            tally['low_root']+=t['root_lowest']==[True,True]
            if 'declined' in x:
                tally['reader_rejected']+=1
                continue
            status=x['status']
            tally[status]+=1
            tally['base_diff']+=not x['base_matches']
            diff=x['diff']
            if status=='declined':tally['decline_changed']+=not x['same_as_ordinary'] or bool(diff['added']+diff['removed'])
            if status=='played':
                tally['isolated']+=bool(diff.get('exact') and not diff['outside'] and
                    diff['same_clock'] and diff['same_register'] and diff['same_left'] and not x['errors'])
            tally['outside']+=bool(diff['outside'])
            tally['earlier']+=bool(diff['earlier'])
            tally['new_join_faults']+=bool(x['errors'])
        return dict(tally)
    cm=[row for row in allsites if row[1]['bass'][0] in (44,56)]
    packed=dict(archive=result['archive'],readings=len(records),calls=len(records)+sum('comparison' in r for r in records.values())+len(allsites),declined_calls=decline,
                prior_matches=[sum(matched),len(matched)],Cm=count(cm),
                contexts={k:count([row for row in cm if row[1]['context']==k]) for k in ('terminal','return','pre-ending')},
                Cm_bass2=count([row for row in cm if row[1]['bass'][0]==44]),
                Em=count([row for row in allsites if row[1]['bass'][0]==45]))
    print(json.dumps(packed,indent=1))
    (dest/'summary.json').write_text(json.dumps(packed,indent=1)+'\n')
    return packed
if __name__=='__main__':summarize()
