"""Pair R044 with R042 original performances and R043 held-seventh repairs."""
from collections import Counter
from pathlib import Path
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from replay import PINS,HERE,OLD,DATA,sha
import audit,compare,collateral

R42=audit.BASE
R43='player-5e8929a885f9'
OLD_PINS=('a6ea95c6c400ae78b7a44fd9b8afee07f958a896472d79d02026ee5c8c0ee0fa',
          '5274c6a4e195947ecb8774303fa909e138cd655c10cc71e85369bb7f499129d4')


def directions(p):
    if p['status']!='played':return set()
    return collateral.marks(p)


def cadence_report(records):
    counts=[]
    outgoing=[]
    missed=[]
    for lines in records:
        counts.append(Counter(t[0] for p in lines for t in directions(p)))
        outgoing.append(sum(t[1]-1 in p['recognized'] for p in lines for t in directions(p)))
        missed.append({p['index']:collateral.terminal(p) for p in lines
                       if p['status']=='played' and collateral.terminal(p)})
    moves=[]
    for a,b,c in zip(*records,strict=True):
        m,n,q=map(directions,(a,b,c))
        if m==n==q:continue
        previously_lost=m-n
        loss=m-q
        windows=[]
        for event in sorted({s[2] for s in previously_lost|loss}):
            windows.append([collateral.window(x,event) if x['status']=='played' else None for x in (a,b,c)])
        moves.append(dict(index=a['index'],prior_missing=sorted(previously_lost),
                       restored=sorted(previously_lost&q),missing=sorted(loss),
                       added=sorted(q-m),prior_replacements=sorted(n-m),windows=windows))
    return dict(counts=counts,leaving_retained_joins=outgoing,terminal_probe_missing=missed,
             lost_in_43=sum(len(r['prior_missing']) for r in moves),
             recovered=sum(len(r['restored']) for r in moves),absent=sum(len(r['missing']) for r in moves),
             additions=sum(len(r['added']) for r in moves),cases=moves)


def prefix(a,b,slot):
    t=round(960*a['structure'][slot]['t'])
    assert round(960*b['structure'][slot]['t'])==t
    def before(piece):
        return [r for r in piece['rows'] if r['tick']<t]
    def attacks(piece):
        return sorted((r['tick'],r['pitch']) for r in before(piece) if r['track']==2)
    def clipped(piece):
        return sorted((r['track'],r['tick'],r['pitch'],min(t,r['end'])) for r in before(piece))
    def clock(piece):return [r for r in piece['tempo'] if r[0]<t]
    return dict(slot=slot,tick=t,clock=clock(a)==clock(b),upper_attacks=attacks(a)==attacks(b),
                clipped_contacts=clipped(a)==clipped(b),full_assignments=before(a)==before(b),
                replaced=[r for r in before(a) if r not in before(b)],
                inserted=[r for r in before(b) if r not in before(a)])


def support_witness(piece,join):
    keys=[list(audit.contact(n)) for n in piece['rows'] if n['tick']<join['stop']
          and n['end']>join['start'] and n['pitch'] in join['source']+join['destination']]
    return {k:join[k] for k in ('slot','start','join','stop','source','destination',
                                'held','overlap')} | dict(keys=keys)


def against(records,rows,i):
    answer=[]
    for p,q,a,b in zip(records[i],records[2],rows[i],rows[2],strict=True):
        if p['status']!='played' or q['status']!='played':continue
        pair=compare.changes(p,q,a,b)
        if i==1:
            # The native rehearsal names the pre-repair reference, not R043.
            for key in ('mode','pinned','discrepancies','prefix_clock','prefix_fingers','prefix_keys',
                        'prefix_lower','prefix_attack_cost','prefix_contact_cost','first_approach'):
                pair.pop(key)
            missing=directions(records[0][p['index']])-directions(p)
            if missing:pair['prior_to_backward_slot']=prefix(p,q,min(z[1]-1 for z in missing))
            if not pair['same']:
                pair['support']=[support_witness(q,s) for s in b['joins']]
        answer.append(pair)
    return answer


def direct_summary(pairs):
    diff=[x for x in pairs if not x['same']]
    js=[j for x in diff for j in x['joins']]
    def cost(k):return {d:sum(x[k][d] for x in diff) for d in ('old','new','dropped','added')}
    return dict(n=len(pairs),same=len(pairs)-len(diff),changed=[x['index'] for x in diff],
              changed_preserved={k:sum(x[k] for x in diff) for k in ('clock','registration','lower','lower_keys')},
              attacks=cost('right'),contacts=cost('contacts'),ties=Counter(j['tie'] for j in js),
              gained80=[[x['index'],j['slot']] for x in diff for j in x['joins'] if j['new_ms80'] and not j['old_ms80']],
              lost80=[[x['index'],j['slot']] for x in diff for j in x['joins'] if j['old_ms80'] and not j['new_ms80']],
              details=diff)


def load(player):
    base,ref,first=audit.read(R42)
    middle,old,second=audit.read(R43)
    assert (first['capture'],second['capture'])==OLD_PINS
    doc=json.loads((DATA/(player.name+'.json')).read_bytes())
    assert doc['archive']==sha(player.with_suffix('.zip').read_bytes())
    assert doc['driver']==sha((HERE/'replay.py').read_bytes())
    original=audit.DATA
    try:
        audit.DATA=DATA
        current,new,third=audit.read(player.name)
    finally:audit.DATA=original
    seals=dict(baseline=first,previous=second,candidate=third,driver=doc['driver'],
               dependencies=PINS,method=sha(Path(__file__).read_bytes()))
    return [base,middle,current],[ref,old,new],seals


def verify(player):
    rows,records,seals=load(player)
    report=cadence_report(records)
    assert [sum(c.values()) for c in report['counts'][:2]]==[116,112] and report['lost_in_43']==6
    totals=[]
    for group in rows:
        result=audit.totals(group)
        result['complete_takes_at_80ms']=sum(x['ok'] and all(j['ms80'] for j in x['joins']) for x in group)
        totals.append(result)
    first=against(records,rows,0)
    last=against(records,rows,1)
    ideal=[r for r in first if r['was_complete']]
    repairs=[r for r in first if not r['was_complete']]
    paired=direct_summary(last)
    assert len(rows[2])==96
    summary=dict(pins=seals,totals=totals,cadences=report,accepted42=compare.summary(ideal),
        repaired42=compare.summary(repairs),vs43=paired,
        changes_from42=[r for r in first if not r['same'] or not r['was_complete']])
    (DATA/(player.name+'-paired.json')).write_text(json.dumps(dict(vs42=first,vs43=last,rows=rows[2]),sort_keys=True)+'\n')
    (HERE/(player.name+'.json')).write_text(json.dumps(summary,indent=1)+'\n')
    print(totals[-1])
    print({k:v for k,v in report.items() if k!='cases'})
    print({k:v for k,v in paired.items() if k!='details'})
    print(summary['repaired42'])
    for item in paired['details']:
        print(item['index'],item.get('prior_to_backward_slot'),item['right'],
              [(j['slot'],j['old_support'],j['new_support'],j['tie']) for j in item['joins']])


if __name__=='__main__':verify(Path(sys.argv[1]).resolve())
