"""Sealed paired comparisons. Report activity on all common calls and at the written joins."""
from collections import Counter
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from measure import (HERE,DATA,LOCAL,ARCHIVES,KEYS,ROLES,compare,summary,read,sha,encode)


def count(pairs):
    delta={}
    for key in KEYS:
        vals=[(a['counts'][key],b['counts'][key]) for a,b in pairs]
        delta[key]=dict(before=sum(a for a,b in vals),after=sum(b for a,b in vals),
                        more=sum(a<b for a,b in vals),less=sum(a>b for a,b in vals),
                        equal=sum(a==b for a,b in vals))
    return delta


def marked(old,new):
    left=set(old['marks'])
    right=set(new['marks'])
    return dict(index=old['index'],kept=len(left&right),lost=sorted(left-right),added=sorted(right-left))


def changes(a,b,p,q):
    idx=a['index']
    assert idx==b['index']==p['index']==q['index']
    out=compare.changes(p,q,a,b)
    out['marks']=marked(a,b)
    differences=[]
    old_j={j['slot']:j for j in a['joins']}
    new_j={j['slot']:j for j in b['joins']}
    for x,y in zip(a['slots'],b['slots'],strict=True):
        k=x['slot']
        assert k==y['slot'] and x['role']==y['role']
        changed=x['upper']!=y['upper']
        labels=x['counts']!=y['counts'] or x['kinds']!=y['kinds']
        if not changed and not labels:continue
        old_keys=[m for start,end,m in x['upper']]
        new_keys=[m for start,end,m in y['upper']]
        t=k-1 if x['role']=='arrival' else k
        join=old_j.get(t)
        diff=dict(slot=k,role=x['role'],pitch_sequence_changed=old_keys!=new_keys,
                  keys_changed=changed,old_keys=old_keys,new_keys=new_keys,
                  metrics={key:[x['counts'][key],y['counts'][key]] for key in KEYS if x['counts'][key]!=y['counts'][key]})
        if join:
            diff['join_ok']=[join['ok'],new_j[t]['ok']]
            diff['held_pitch']=[join['root'],new_j[t]['root']]
        differences.append(diff)
    out['slot_changes']=differences
    out['count_delta']={key:b['counts'][key]-a['counts'][key] for key in KEYS}
    out['transfers']=[a['transfers'],b['transfers']]
    return out


def compare_arm(left,right,rerun=False):
    a,p,_=left
    b,q,_=right
    allmarks=[marked(x,y) for x,y in zip(a,b,strict=True)]
    rows=[]
    for x,y,pr,qr in zip(a,b,p,q,strict=True):
        if x['status']==y['status']=='played':
            v=changes(x,y,pr,qr)
            if rerun:
                # The rehearsal's reference is its own initial draft, not the previous archive.
                for k in ('pinned','discrepancies','first_approach','prefix_attack_cost','prefix_contact_cost',
                          'prefix_keys','prefix_fingers','prefix_clock','prefix_lower'):
                    v.pop(k)
            rows.append(v)
    changed=[x for x in rows if not x['same']]
    dyads=[(a[v['index']],b[v['index']]) for v in rows]
    slots=[(x,y) for m,n in dyads for x,y in zip(m['slots'],n['slots'],strict=True)]
    def key_sums(name):
        return {k:sum(r[name][k] for r in changed) for k in ('old','new','dropped','added')}
    js=[j for r in changed for j in r['joins']]
    diff=[s for r in changed for s in r['slot_changes']]
    result=dict(common=len(rows),same=len(rows)-len(changed),changed=[x['index'] for x in changed],
                complete_gains=sum(not x['ok'] and y['ok'] for x,y in dyads),
                complete_losses=sum(x['ok'] and not y['ok'] for x,y in dyads),
                unpaired=[i for i,(x,y) in enumerate(zip(a,b)) if 'played'!=x['status'] or 'played'!=y['status']],
                motions=dict(kept=sum(m['kept'] for m in allmarks),lost=sum(len(m['lost']) for m in allmarks),
                    added=sum(len(m['added']) for m in allmarks),changes=[m for m in allmarks if m['lost'] or m['added']]),
                changed_preserving={k:sum(v[k] for v in changed) for k in ('registration','clock','lower','lower_keys')},
                changed_cost=dict(attacks=key_sums('right'),contacts=key_sums('contacts')),
                changes_at_joins=dict(total=len(js),gained=sum(not j['before'] and j['after'] for j in js),
                    lost=sum(j['before'] and not j['after'] for j in js),ties=Counter(j['tie'] for j in js),
                    gain80=sum(not j['old_ms80'] and j['new_ms80'] for j in js),
                    loss80=sum(j['old_ms80'] and not j['new_ms80'] for j in js)),
                changed_upper_slots=sum(s['keys_changed'] for s in diff),
                changed_pitch_slots=sum(s['pitch_sequence_changed'] for s in diff),
                label_only=sum(not s['keys_changed'] for s in diff),passages=count(dyads),slots=count(slots),
                by_role={k:count([(x,y) for x,y in slots if x['role']==k]) for k in ROLES})
    if not rerun:
        result['initially_faulty']=compare.summary([v for v in rows if not v['was_complete']])
        result['already_intact']=compare.summary([v for v in rows if v['was_complete']])
    return result,rows


def by_reference(base,previous,candidate):
    bins={'corrected':[],'previously_intact':[],'still_faulty':[]}
    for old,ref,new in zip(base[0],previous[0],candidate[0],strict=True):
        if any(r['status']!='played' for r in (old,ref,new)):continue
        for x,y in zip(old['joins'],ref['joins'],strict=True):
            j=x['slot']+1
            category='still_faulty' if not y['ok'] else 'previously_intact' if x['ok'] else 'corrected'
            bins[category].append((ref['slots'][j],new['slots'][j]))
    return {k:dict(n=len(group),arrival=count(group)) for k,group in bins.items()}


def compute(player=None):
    baseline,prior=[read(LOCAL/rel) for rel in ARCHIVES]
    arms=[baseline,prior]
    if player is not None:arms.append(read(player))
    names=[a[2]['player'] for a in arms]
    draft=dict(analysis=sha(Path(__file__).read_bytes()),pins=[a[2] for a in arms],
               order=names,totals=[summary(a[0]) for a in arms])
    comparisons=[('baseline',baseline,prior,False)]
    if player:
        comparisons.extend([('from42',baseline,arms[-1],False),('from44',prior,arms[-1],True)])
        draft['arrival_by_initial_state']=by_reference(*arms)
    details={}
    for key,x,y,rerun in comparisons:
        summary_row,paired=compare_arm(x,y,rerun)
        draft[key]=summary_row
        details[key]=paired
    stem=player.name if player else 'sealed-baseline'
    if player:
        draft['changes']=[r for r in details['from44'] if not r['same']]
    (DATA/(stem+'-comparison.json')).write_bytes(encode(details))
    location=HERE if player else DATA
    raw=(json.dumps(draft,indent=1,allow_nan=False)+'\n').encode()
    out=location/(stem+'-results.json')
    if out.exists():assert raw==out.read_bytes()
    else:out.write_bytes(raw)
    print(sha(raw))


if __name__=='__main__':compute(Path(sys.argv[1]).resolve() if len(sys.argv)>1 else None)
