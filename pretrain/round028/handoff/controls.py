"""Distinguish a changed past from a new fingering on the first 120 ms only."""
import sys,json
from itertools import product
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from study import (HERE, MS, PPQ, keyaudit, fingers15, substitution15, live, read, segment, segments,
                   transfers, note, physical, decode, bound, joined, check)


def check_controls(label,row):
    a,b=[segment(v) for v in row['winners']]
    prior=read(HERE/'results.json')['results'][label]
    assert prior['segments']==[v['evidence'] for v in (a,b)]
    numerator=prior['numerator']
    t=keyaudit.clock(b['tempo'])
    targets=[i for i,n in enumerate(b['rows']) if n['track']==2 and 'transfer' not in n and t(n['tick'])<120*MS]
    assert 1<=len(targets)<=5
    options=[]
    for fingers in product(range(1,6),repeat=len(targets)):
        new=b['rows'][:]
        edits=[]
        for i,f in zip(targets,fingers):
            n=new[i]
            if n['finger']!=f:
                new[i]=dict(n,finger=f)
                edits.append((n['tick'],n['pitch'],n['finger'],f))
        if not substitution15.verify(*decode(new,b['tempo']),new):
            continue
        future=dict(b,rows=new)
        limits=bound(a,future)
        lower=limits[0][0] if limits else 0
        state=check((a,future),lower)
        if state['keys'] and state['physical']:
            options.append((lower,len(edits),edits,state['original']))
    winner=min(options)
    delay,_,edits,strict=winner
    # A changed prefix can be an apparent success after a complete re-solve.
    source,tempo,start=joined(a,b,prior['first_ms']['replanned']*MS)
    rebuilt=substitution15.solve(*decode(source,tempo))
    assert rebuilt['passed'] and substitution15.verify(*decode(source,tempo),rebuilt['assignments'])
    identity={note(n):n for n in rebuilt['assignments']}
    past=sum(identity[note(n)]!=n for n in a['rows'])
    result=dict(right_attacks=len(targets),combinations=5**len(targets),feasible=len(options),
                best_ms=delay/MS,future_edits=edits,strict=strict,
                replanning_ms=prior['first_ms']['replanned'],replanning_earlier_changes=past)
    if label=='minor':
        time=keyaudit.clock(a['tempo'])
        data=transfers(a['rows'],a['tempo'])
        mismatch,=[v for v in data if tuple(v['original'])!=tuple(v['selected'])]
        i,=[i for i,n in enumerate(a['rows']) if n['pitch']==mismatch['pitch'] and n['tick']==mismatch['tick']]
        r=a['rows'][i]
        # The candidate ends no later than the prior cut. The slot heuristic
        # depends on the shortened key and events strictly inside its span.
        # All future notes start at or after the cut, outside both candidate
        # windows and their quiet margins. The selector cannot move back.
        assert r['end']==a['cut']
        x,y=mismatch['selected']
        assert time(y)+35*MS<time(a['cut'])
        assert (x,y)==substitution15._slot(note(r),time,MS,a['tempo'])
        replay=a['rows'][:]
        replay[i]=dict(r,transfer=dict(r['transfer'],start=x,end=y))
        # This edit deliberately changes a prior transfer and is ineligible.
        retimed=check((dict(a,rows=replay),b),numerator)
        assert not retimed['original'] and not retimed['physical']
        contacts=segments(replay)
        collisions=[]
        for j,(owner,n) in enumerate(contacts):
            for old,m in contacts[:j]:
                if old!=owner and not fingers15.verify(*decode([n,m],a['tempo']),[n,m]):
                    collisions.append([[v['pitch'],v['finger'],v['tick'],v['end']] for v in (m,n)])
        assert len(collisions)==2
        result['retimed_old_transfer']=dict(ms_earlier=(time(r['transfer']['start'])-time(x))/MS,
                                              at_ms=numerator/MS,verified=retimed,eligible=False,
                                              conflicting_contacts=collisions)
        # Exact eligibility at one shifted center is not general permission
        # to keep invalid transfers. Corrupt overlap by 25 ticks.
        invalid=a['rows'][:]
        invalid[i]=dict(r,transfer=dict(r['transfer'],end=r['transfer']['end']-25))
        try:
            physical(invalid,a['tempo'])
        except AssertionError:
            result['shortened_overlap_detected']=True
        else:
            raise AssertionError('Invalid overlap admitted')
        assert not substitution15.verify(*decode(invalid,a['tempo']),invalid)
    print(label,result)
    return result


if __name__=='__main__':
    report={k:check_controls(k,v) for k,v in live['scores'].items()}
    (HERE/'controls.json').write_text(json.dumps(report,indent=1,allow_nan=False)+'\n')
