"""Replay every request and reconstruction. Check the seven failures without the search graph."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import sys,json
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from material import pair,PANEL,LOCK,handoff as h
from study import fingers15,substitution15,keyaudit,note,decode,fingerprint,MS,PPQ


def blocked(rows,tempo,prefix,start):
    """At 80 ms, exhaust all incoming right contacts up to the first empty frontier.

    Use only the archive's direct two-contact test. Do not read graph edges,
    consult the main dynamic program or impose original future fingering.
    """
    time=keyaudit.clock(tempo)
    contacts=sorted(((i,n) for i,n in h.segments(rows) if n['track']==2),key=lambda v:note(v[1]))
    previous=[(k,n) for k,n in contacts if k<prefix]
    incoming=[(k,n) for k,n in contacts if k>=prefix]
    assert time(start)-time(max(n['end'] for k,n in previous))>=80*MS
    frontier=[previous]
    for index,(owner,n) in enumerate(incoming):
        nxt=[]
        for prior in frontier:
            for f in ([n['finger']] if 'transfer' in n else range(1,6)):
                contact=dict(n,finger=f)
                if all(fingers15.verify([note(r),note(contact)],tempo,PPQ,[r,contact])
                       for j,r in prior if j!=owner):
                    nxt.append(prior+[(owner,contact)])
        if not nxt:
            return dict(at_attack=index+1,pitch=n['pitch'],ms=(time(n['tick'])-time(start))/MS,states=len(frontier))
        assert len(nxt)<10000
        frontier=nxt
    raise AssertionError('A right hand survived the claimed failure')


def prove(parts,record):
    a,b=parts
    first=len(a['rows'])
    count=Counter()
    seen=set()
    for method,proposal in record['offers'].items():
        if proposal['hash'] in seen:
            continue
        seen.add(proposal['hash'])
        rows,tempo,start=h.joined(a,b,proposal['ms']*MS)
        notes=decode(rows,tempo)
        before=[(i,n) for i,n in enumerate(rows) if 'transfer' in n]
        for t,pitch,hand,old,new in proposal['edits']:
            i,=[i for i,v in enumerate(rows) if v['tick']==start+t and v['pitch']==pitch and v['hand']==hand]
            assert i>=first and rows[i]['finger']==old and 'transfer' not in rows[i]
            assert method!='fixed' and (method=='both' or hand=='R')
            rows[i]=dict(rows[i],finger=new)
        assert rows[:first]==a['rows'] and fingerprint(rows)==proposal['hash']
        assert [(i,n) for i,n in enumerate(rows) if 'transfer'in n]==before
        assert notes==decode(rows,tempo) and keyaudit.scan(*notes)['passed']
        assert substitution15.verify(*notes,rows) and h.physical(rows,tempo)
        count.update(witnesses=1,prefix_contacts=first,transfers=len(before))
        if before:
            i,n=before[0]
            rows[i]=dict(n,transfer=dict(n['transfer'],end=n['transfer']['end']+1))
            assert not substitution15.verify(*notes,rows)
            count['transfer_mutation_rejected']+=1
    return count


def main():
    resultpath=HERE/'results.json'
    report=h.read(resultpath)
    assert report['lock']==LOCK
    totals=Counter()
    failures=[]
    clipped=[]
    improved=[]
    for spec,record in zip(PANEL['items'],report['rows'],strict=True):
        parts,evidence=pair(spec)
        assert all(evidence[k]==record[k] for k in evidence)
        seed=spec['first']['seed']
        pref=parts[0]
        if record['status']=='segment rejection':
            d=decode(pref['rows'],pref['tempo'])
            assert not substitution15.verify(*d,pref['rows'])
            try:
                valid=h.physical(pref['rows'],pref['tempo'])
            except AssertionError:
                valid=False
            choices=substitution15._options(d[0],keyaudit.clock(d[1]),MS,d[1])
            for j,n in enumerate(sorted(pref['rows'],key=note)):
                if 'transfer' not in n:
                    continue
                tr=n['transfer']
                requested=(tr['start'],tr['end'])
                if choices.get(j)!=requested:
                    assert n['end']==pref['cut']
                    clipped.append(dict(seed=seed,pitch=n['pitch'],actual=requested,recomputed=choices.get(j),
                                        intervals_valid=valid))
            continue
        if record['status']=='unresolved':
            raw,tempo,start=h.joined(*parts,80*MS)
            assert keyaudit.scan(*decode(raw,tempo))['passed']
            assert not substitution15.verify(*decode(raw,tempo),raw)
            rejection=blocked(raw,tempo,len(pref['rows']),start)
            failures.append(dict(rejection,seed=seed))
            continue
        totals.update(prove(parts,record))
        offers=record['offers']
        fixed=offers['fixed']['ms']
        assert fixed==int(-(-round(record['zero']['bound_ms']*MS)//MS))
        best=offers['both']
        if best['ms']<fixed:
            improved.append(dict(seed=seed,old=fixed,new=best['ms'],edits=best['edits'],last_ms=best['last_ms']))
    assert len(failures)==7 and len(clipped)==5 and len(improved)==8
    assert totals['transfer_mutation_rejected']>0
    out=dict(source=sha256(resultpath.read_bytes()).hexdigest(),replayed=totals,blocked=failures,
             clipped=clipped,improved=improved)
    print(out)
    (HERE/'checks.json').write_text(json.dumps(out,indent=1,sort_keys=True,allow_nan=False)+'\n')


if __name__=='__main__':
    main()
