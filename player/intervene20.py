"""Paired feedback interventions and negative controls on actual emitted MIDI."""
import json,math,hashlib
from pathlib import Path
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import compare20,assess10,assess15,keyaudit,play,voice20,numpy as np

def view(p):
    data=assess10.encode(p);notes,t,q=keyaudit.decode(data)
    windows=[]
    for s in p['structure']:
        a=round(s['t']*q);b=round((s['t']+s['d'])*q)
        windows.append(sorted((m,max(x,a),min(y,b))for x,y,m,h in notes if h==2 and x<b and y>a))
    return windows
def paired(args):
    name,c=args;opts=c.get('rh_options',{})
    p=play.perform(**c);P=view(p)
    def other(new):
        q=play.perform(**dict(c,rh_options=dict(opts,**new)))
        t=assess15.audit(q,q['right'])['stats']
        assert not any(t[k]for k in ['hard','missing','hammer_pairs','cadential_gaps','no_fingering'])
        return q
    replay=other(dict(replay=P))
    assert assess10.encode(p)==assess10.encode(replay)
    assert p['voicelines']==replay['voicelines']
    rows=p['voicelines'];seq=[i for i,r in enumerate(rows)if r['heard20']['beats']]
    if not seq:return dict(name=name,played=0,replay=True)
    answer=dict(name=name,played=len(seq),replay=True)
    for mode in ('plain','even'):
        i=seq[0]
        q=other(dict(contrast20={i:mode}));Q=view(q)
        assert P[:i+1]==Q[:i+1],(name,i)
        changed=[j for j in range(i+1,len(P))if P[j]!=Q[j]]
        probs=[j for j in range(i+1,len(P))if rows[j]['choice20']['signs']!=q['voicelines'][j]['choice20']['signs']]
        counts=Counter()
        frozen=[]
        for j in range(i+1,len(P)):
            if j>min(changed,default=len(P)):break
            a,b=[item['voicelines'][j]for item in [p,q]]
            l=a['choice20'];r=b['choice20']
            delta=max(abs(np.array(l['signs'])-np.array(r['signs'])).ravel())
            if delta>0 and j>i+2 and p['structure'][i]['cycle']<p['structure'][j]['cycle']:
                frozen.append((j,float(delta)))
        def trace(t,j):
            s=t['structure'][j];r=t['voicelines'][j]
            return dict(slot=j,pass_number=s['cycle']+1,choice=r['choice20']['signs'][2],played=r['heard20'],notes=view(t)[j])
        m=dict(index=i,prefix_equal=True,first_changed=changed[0]if changed else None,changed=len(changed),later_posterior=len(probs),
               on_later_pass_before_any_note_changed=frozen,observed=trace(p,i))
        if changed:
            j=changed[0];m.update(original=trace(p,j),altered=trace(q,j))
        answer[mode]=m
    return answer

def main():
    anchors=compare20.prompts()
    jobs=[(k,anchors[k])for k in ['two','reprises','ground','passacaglia','sixths']]
    with ProcessPoolExecutor(max_workers=4)as pool:rows=list(pool.map(paired,jobs))
    for r in rows:
        print(r['name'],r['played'],[(k,r[k]['index'],r[k]['first_changed'],r[k]['changed'],len(r[k]['on_later_pass_before_any_note_changed']))for k in ['plain','even']if k in r],flush=True)
    Path('results/intervene20.json').write_text(json.dumps(rows,indent=1))
    assert any(r['plain']['on_later_pass_before_any_note_changed']for r in rows if 'plain'in r)
    assert any(r['even']['changed']for r in rows if 'even'in r)
if __name__=='__main__':main()
