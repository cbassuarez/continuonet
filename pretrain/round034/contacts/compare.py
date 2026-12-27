"""Contact-level comparison using rejected R033 candidates only as observations."""
from collections import Counter
from pathlib import Path
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import replay


def span(tempo,start,end):
    # Microseconds per quarter, 960 ticks per quarter. Integrate across tempo changes.
    assert tempo[0][0]==0 and end>=start
    return round(sum(max(0,min(end,b)-max(start,a))*m for (a,m),b in
                     zip(tempo,[t for t,_ in tempo[1:]]+[end]))/960000,6)


def calcs(a,b,source):
    assert a['cfg']==b['cfg']
    assert a['pin'].startswith(replay.PINS[33][0]) and b['pin'].startswith(replay.PINS[34][0])
    before,after=a['evidence'],b['evidence']
    assert before['sha']==source['midi'] and before['rejected'] and not after['rejected']
    assert after['index']==before['index']==source['slot']
    j=source['slot']
    x,y=before['slots'][j],after['slots'][j]
    t0=x['start']
    end=x['arrival']
    assert t0==y['start'] and end==y['arrival']
    assert x['hit']==y['hit']=='played'
    assert x['destination']==y['destination']
    assert [m for t,m in x['path']]==[m for t,m in y['path']]
    assert x['extension'] and y['extension']
    assert len(x['extension'])==len(y['extension'])
    assert all(q['voicing']==u['voicing'] for q,u in zip(before['slots'],after['slots'],strict=True))
    lo,hi=[{(a,m,h):b for a,b,m,h in ev['notes']} for ev in (before,after)]
    old,new=[{(f['tick'],f['pitch'],f['track']):f['finger'] for f in ev['fingers']} for ev in (before,after)]
    left=lambda notes:{k:v for k,v in notes.items() if k[2]!=2}
    assert left(lo)==left(hi) and left(old)==left(new)
    assert all(hi[t,m,2]==u for t,u,m in y['extension'])
    assert hi[y['path'][-1][0],y['path'][-1][1],2]==end
    assert hi[end,y['destination'],2]>end
    assert all(hi[t,m,2]>=min(u,end) for t,u,m in y['holds'])
    held,=x['holds']
    t,goal,pitch=held
    assert pitch==74 and t<t0 and lo[t,pitch,2]<goal
    actual=hi[t,pitch,2]
    earlier=lo[t,pitch,2]
    following=min((v for v,k,h in hi if t0<=v<end and k==pitch and h==2),default=None)
    last=max(u for (v,k,h),u in hi.items() if v<t0)
    silence=span(after['tempo'],min(last,t0),t0)
    changed=[(key,lo[key],hi[key]) for key in sorted(set(lo)&set(hi)) if lo[key]!=hi[key]]
    changed_prior=[(key[0],key[1],p,q) for key,p,q in changed if key[0]<t0]
    fingers=[(key[0],key[1],old[key],new[key]) for key in sorted(set(old)&set(new)) if old[key]!=new[key]]
    simplified=lambda ev:[s['slot'] for s in ev['slots'] if s['simplified']]
    assert simplified(before)==simplified(after)
    assert not before['revoice'] and not after['revoice']
    compare=Counter()
    for key,p in lo.items():
        if key not in hi or hi[key]!=p:
            compare['removed']+=1
    for key,p in hi.items():
        if key not in lo or lo[key]!=p:
            compare['added']+=1
    g,h=[s['groups'][-1] for s in (before,after)]
    assert g['deny']==h['deny'] and not g['failed'] and not h['failed']
    assert len(lo)==len(old) and len(hi)==len(new)
    if source['grid']=='quarter':
        assert set(lo)==set(hi) and compare['removed']==1 and old==new
        assert y['holds']==[held] and actual==goal and before['tempo']==after['tempo']
    else:
        assert not y['holds'] and actual<t0<following and silence>0
        assert hi[following,pitch,2]>following
    changed_clock=[(start,q,r) for (start,q),(t2,r) in zip(before['tempo'],after['tempo'],strict=True)
                   if start==t2 and q!=r]
    assert [a for a,b in before['tempo']]==[a for a,b in after['tempo']]
    return dict(grid=source['grid'],meter=source['meter'],style=source['style'],seed=source['seed'],
        rejected_digest=before['sha'],accepted_digest=after['sha'],new_hold_count=len(y['holds']),
        support=dict(pitch=pitch,start=t,promised=goal,rejected_release=earlier,
                     final_release=actual,honored_old=actual>=goal,
                     duration_delta_ms=round(span(after['tempo'],t,actual)-span(before['tempo'],t,earlier),6),
                     reattack=following,rest_ms=None if following is None else span(after['tempo'],actual,following)),
        silence_before_approach_ms=silence,clock_changes=changed_clock,
        measured_duration_delta_ms=round(span(after['tempo'],0,max(hi.values()))-
                                        span(before['tempo'],0,max(lo.values())),6),
        attacks_before_approach_same={key for key in lo if key[0]<t0}=={key for key in hi if key[0]<t0},
        cadence_attacks=len(y['path']),extension_notes=len(y['extension']),target_tick=end,
        cadence_max_shift_ticks=max(abs(v-u) for (v,k),(u,m) in zip(x['path'],y['path'],strict=True)),
        contacts=compare,changed_prior=changed_prior,changed_fingers=fingers,
        same_left_ticks=True,same_voicings=True,slot=j,added_early=sorted(set(h['early'])-set(g['early'])),
        simplified=simplified(after),attempt_count=[len(before['groups']),len(after['groups'])],
        new_order_requests=[r for r in h['requests'] if r not in g['requests']],
        dropped_order_requests=[r for r in g['requests'] if r not in h['requests']])


def main():
    a,b=[list(map(json.loads,(replay.OUT/f'traces{v}.jsonl').read_text().splitlines())) for v in (33,34)]
    source=json.loads((replay.SOURCE/'lifts.json').read_text())['rows']
    result=[calcs(x,y,r) for x,y,r in zip(a,b,source,strict=True)]
    assert len(result)==12
    report=dict(before=a[0]['pin'],after=b[0]['pin'],cases=result)
    (replay.HERE/'results.json').write_text(json.dumps(report,indent=1)+'\n')
    for r in result[::6]:
        print(r)


if __name__=='__main__':
    main()
