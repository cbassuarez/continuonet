"""Paired change and off-meter fallback, after both panels. No player imports."""
from collections import Counter,defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
LOCAL=HERE.parents[2]/'local/round033/recognize'
SUPPORTED={'3/4':('chaconne','passacaille'),'6/8':('sicilienne','gigue')}

def digest(path):
    return sha256(path.read_bytes()).hexdigest()

def load(name):
    stats=json.loads((HERE/(name+'.json')).read_bytes())
    path=LOCAL/(name+'.jsonl')
    assert stats['pins']['observations']==digest(path)
    header,*rows=map(json.loads,path.read_bytes().splitlines())
    assert all(stats['pins'][k]==v for k,v in header.items())
    return stats,rows

def phase_counts(name,stats):
    path=LOCAL/(name+'-folds.json')
    assert digest(path)==stats['pins']['folds']
    counts={}
    for tag,groups in json.loads(path.read_bytes()).items():
        if '6/8 sicilienne gigue' not in tag:continue
        examples=[r['vectors'] for group in groups for r in group['rows']]
        counts[tag]={k:[sum(v[i][k] for v in examples) for i in range(2)]
                     for k in ('dotted','equal','strikes','halfway')}
    return counts

def isolation(rows):
    """Post-panel diagnostic. Only upper onsets may move in this subset."""
    result={}
    for row in rows:
        q=row['common']
        names=SUPPORTED[q['meter']]
        key=' '.join([row['clock'],*names,q['instrument']])
        stats=result.setdefault(key,dict(complete=0,changed=0,same_clock=0,
                                         same_clock_left=0,upper_attacks_only=0))
        a,b=[row['rows'][s] for s in names]
        if 'declined' in a or 'declined' in b:continue
        stats['complete']+=1
        if a['notes']==b['notes']:continue
        stats['changed']+=1
        if a['tempo']!=b['tempo']:continue
        stats['same_clock']+=1
        if [n for n in a['notes'] if n[3]!=2]!=[n for n in b['notes'] if n[3]!=2]:continue
        stats['same_clock_left']+=1
        upper=[sorted((k,v,t) for t,v,k,h in r['notes'] if h==2) for r in (a,b)]
        if [(k,v) for k,v,t in upper[0]]!=[(k,v) for k,v,t in upper[1]]:continue
        changes=[[k,v,t,u] for (k,v,t),(_,_,u) in zip(*upper,strict=True) if t!=u]
        assert changes
        stats['upper_attacks_only']+=1
        stats.setdefault('first',dict(line=row['line'],seed=q['seed'],changes=changes))
    return result

def main(name):
    assert __debug__
    stats,base=load('a3989ae6308c')
    trial,rows=load(name)
    pins=trial['pins']
    assert not stats['pins']['dance'] and pins['dance']
    for key in ('plan','panel','replay','scorer'):
        assert pins[key]==stats['pins'][key]
    groups=defaultdict(Counter)
    failed=[]
    for before,after in zip(base,rows,strict=True):
        assert before['line']==after['line'] and before['clock']==after['clock']
        common=after['common'].copy()
        assert common.pop('upper')=='dance' and common==before['common']
        meter=common['meter']
        assert before['rows'].keys()==after['rows'].keys()
        for style,new in after['rows'].items():
            old=before['rows'][style]
            enabled=style in SUPPORTED[meter]
            tag=' '.join([before['clock'],meter,style,'supported' if enabled else 'fallback'])
            totals=groups[tag]
            totals['attempted']+=1
            if 'declined' in old or 'declined' in new:
                totals['old_declined']+='declined' in old
                totals['new_declined']+='declined' in new
            else:
                assert new['score']==old['score']
                totals['complete']+=1
                totals['midi_changed']+=old['midi']!=new['midi']
                totals['clock_changed']+=new['tempo']!=old['tempo']
                totals['contacts_changed']+=new['notes']!=old['notes']
                totals['left_changed']+=([n for n in new['notes'] if n[3]!=2]!=
                                         [n for n in old['notes'] if n[3]!=2])
            if not enabled and new!=old:
                failed.append(dict(group=tag,line=before['line'],seed=common['seed'],instrument=common['instrument']))
    summary=dict(checkpoint=pins['checkpoint'],baseline=stats['pins']['checkpoint'],
                 observations=[stats['pins']['observations'],pins['observations']],
                 script=digest(Path(__file__)),groups=groups,fallback_differences=failed,
                 within_candidate=isolation(rows),phase_totals=dict(
                     base=phase_counts('a3989ae6308c',stats),trial=phase_counts(name,trial)))
    path=HERE/(name+'-change.json')
    path.write_text(json.dumps(summary,indent=1,sort_keys=True)+'\n')
    for suffix in ('supported','fallback'):
        print(suffix,dict(sum((v for k,v in groups.items() if k.endswith(suffix)),Counter())))
    print(path)
    assert not failed,failed[:4]

if __name__=='__main__':
    main(sys.argv[1])
