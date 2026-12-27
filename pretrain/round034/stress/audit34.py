"""Publish checks and exact fingerprints without the complete instrument tracks."""
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import json

BASE='646faf48671a'

def file(p):return sha256(p.read_bytes()).hexdigest()

def compact(v):
    return {k:x for k,x in v.items() if k!='geometry'}

def summary(row):
    v=row['result']
    n=Counter(requests=1)
    if 'reject' in v:
        n['rejections']=1
        return n
    n['accepted']=1
    n['faults']=int('fault' in v)
    n['events']=v['count']
    n['ordered_or_local_lifts']=v['repairs']
    n['with_lifts']=int(v['repairs']>0)
    n['sevenths']=len(v['sevenths'])
    n['sevenths_sustained']=sum(bool(s['contacts']) for s in v['sevenths'])
    n['cadences']=len(v['cadences'])
    n['cadences_with_common_hold']=sum(bool(s['contacts']) for s in v['cadences'])
    n['common_holds']=sum(len(s['contacts']) for s in v['cadences'])
    n['sign_readings']=int(bool(v.get('signs')))
    held_upper=set()
    for sign in v.get('signs',[]):
        n['signs']+=1
        n['role_'+sign['role']]+=1
        n['played_notes']+=len(sign['played'])
        if 'extension' not in sign:continue
        n['paths']+=1
        n['extension_notes']+=len(sign['extension'])
        n['paths_with_support']+=bool(sign['held'])
        n['paths_with_upper_support']+=any(u['note'][3]==2 for u in sign['held'])
        for u in sign['held']:
            a,b,m,h=u['note']
            n['support_count']+=1
            n['upper_supports' if h==2 else 'lower_supports']+=1
            if h==2:held_upper.add((a,m))
            if b<u['required']:n['missed_support']+=1
    n['distinct_upper_supports']=len(held_upper)
    n['upper_support_readings']=int(bool(held_upper))
    n['path_readings']=int(n['paths']>0)
    return n

def compare(previous,rows):
    counts=Counter()
    cases=[]
    for i,(before,after) in enumerate(zip(previous,rows,strict=True)):
        assert before['config']==after['config']
        a,b=before['result'],after['result']
        if 'reject' in a or 'reject' in b:
            if 'reject' in a and 'reject' in b:
                status='rejected_both'
                counts['rejection_diagnostic_changed']+=a!=b
            else:
                status='new_rejection' if 'reject' in b else 'restored'
            counts[status]+=1
            cases.append(dict(index=i,outcome=status,design=before['design'],config=before['config']))
            continue
        fields=[k for k in set(a)|set(b) if a.get(k)!=b.get(k)]
        counts['both_accepted']+=1
        for key in ('midi','assignments','contacts','registration','clock','cadences','sevenths','signs'):
            counts[key+'_changed']+=key in fields
        if fields:
            cases.append(dict(index=i,outcome='changed',fields=sorted(fields),
                              design=before['design'],config=before['config']))
            counts['changed']+=1
        else:
            counts['identical']+=1
    return dict(counts=counts,cases=cases)

def report(here,out,name,pins,rows):
    groups=defaultdict(lambda:defaultdict(Counter))
    total=Counter()
    errors=[]
    compact_rows=[]
    for i,r in enumerate(rows):
        n=summary(r)
        v=r['result']
        total.update(n)
        compact_rows.append(dict(index=i,design=r['design'],result=compact(v)))
        for k,value in [('design',r['design'])]+[(k,r['config'][k]) for k in ('school','instrument','bpm')]:
            groups[k][value].update(n)
        if 'fault' in v or 'reject' in v:
            errors.append(dict(index=i,config=r['config'],problem=v.get('reject',v.get('fault'))))
    record=here/(name+'-fingerprints.jsonl')
    with record.open('w') as f:
        for r in compact_rows:f.write(json.dumps(r,sort_keys=True,separators=(',',':'))+'\n')
    pins.update(audit=file(Path(__file__)),fingerprints=file(record))
    result=dict(pins=pins,total=total,groups=groups,problems=errors)
    if name!=BASE:
        oldpath=out/(BASE+'.jsonl')
        base=json.loads((here/(BASE+'.json')).read_bytes())
        assert base['pins']['observations']==file(oldpath)
        old,*previous=map(json.loads,oldpath.read_bytes().splitlines())
        assert all(pins[k]==old[k] for k in ('requests','plan','panel','script'))
        result['baseline']=base['pins']['observations']
        result['comparison']=compare(previous,rows)
        print('comparison',dict(result['comparison']['counts']))
    print('coverage',dict(total))
    (here/(name+'.json')).write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
    assert total['faults']==0 and total['missed_support']==0
    if name!=BASE:
        v=result['comparison']['counts']
        assert not v['new_rejection'] and not v['midi_changed'] and not v['assignments_changed']
