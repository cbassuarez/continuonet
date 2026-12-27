"""Secondary diagnosis on locked outputs. No extra realizations."""
from collections import Counter
from pathlib import Path
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit import BASE,read
from capture import HERE,sha


def marks(p):
    answer=set()
    for c in p['cadences']:
        a,b=c['approach'],c['arrival']
        left,right=p['structure'][a],p['structure'][b]
        cut=round(960*right['t'])
        for role,r,m,n in c['motions']:
            assert (left['voicing'][r],right['voicing'][r])==(m,n)
            assert any(q['pitch']==m and q['track']==2 and q['end']==cut for q in p['rows'])
            assert any(q['pitch']==n and q['track']==2 and q['tick']==cut for q in p['rows'])
            answer.add((c['level'],a,b,role,r,m,n))
    return answer


def terminal(p):
    s=p['structure'][-1]
    assert p['cadences'][-1]['kind']=='authentic' and p['cadences'][-1]['arrival']==s['event']
    tick=round(960*s['t'])
    probe=tick+round(s['d']*960)//5
    heard=[q['pitch'] for q in p['rows'] if q['track']==2 and q['tick']<=probe<q['end']]
    return sorted(set(s['voicing'])-set(heard))


def window(p,j):
    t=round(960*p['structure'][j]['t'])
    upper=sorted([q['tick'],q['end'],q['pitch']] for q in p['rows']
                if q['track']==2 and q['end']>=t-120 and q['tick']<t+120)
    return dict(join=t,slots=[[x['event'],x['b'],x['voicing']] for x in p['structure'][max(0,j-3):j+1]],
                upper_near_seam=upper)


def hand(h):
    return {k:v for k,v in h.items() if k not in ('tick','end')}


def main():
    player=Path(sys.argv[1]).name
    before,left,old=read(BASE)
    after,right,new=read(player)
    pairs=HERE/(player+'-paired.json')
    detail=json.loads(pairs.read_bytes())
    assert detail['new']==new and detail['old']==old
    changed={}
    counts=[Counter(),Counter()]
    incompletes=[]
    updated=[]
    assignment=Counter()
    for x,y,p,q in zip(before,after,left,right,strict=True):
        idx=x['index']
        if p['status']!='played' or q['status']!='played':continue
        a,b=marks(p),marks(q)
        for n,group in enumerate((a,b)):counts[n].update(t[0] for t in group)
        for i,j in zip(x['joins'],y['joins'],strict=True):
            if p['midi']!=q['midi'] and i['held'] and j['held']:
                assignment['same' if hand(i['held'])==hand(j['held']) else 'changed']+=1
            if not i['ok'] or i['ms80']!=j['ms80']:
                updated.append(dict(index=idx,slot=i['slot'],was_correct=i['ok'],correct=j['ok'],
                                    old_pair_ms=i['overlap'],new_pair_ms=j['overlap']))
        if terminal(p) or terminal(q):
            incompletes.append(dict(index=idx,old_missing=terminal(p),new_missing=terminal(q)))
        if a!=b:
            events=sorted({m[2] for m in a^b})
            changed[idx]=dict(lost=sorted(a-b),added=sorted(b-a),
                          windows=[dict(before=window(p,j),after=window(q,j)) for j in events])
    summary=dict(method=sha(Path(__file__).read_bytes()),paired=sha(pairs.read_bytes()),motions=counts,
                 changed=changed,incomplete_terminal_at_one_fifth=incompletes,
                 prior_held_assignments_on_changed=assignment,overlap=updated)
    (HERE/(player+'-collateral.json')).write_text(json.dumps(summary,indent=1)+'\n')
    print(counts,list(changed),incompletes,assignment)


if __name__=='__main__':main()
