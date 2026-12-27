"""Keep the destination schedule frozen and ask which earlier closed steps physically fit."""
from collections import Counter
from types import SimpleNamespace
from pathlib import Path
import json
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from capture import panels,install,HERE,OUT
import anatomy

UNIT=960000


def note(n):
    return n['tick'],n['end'],n['pitch'],n['track']


def row(v):
    m,x,y,label=v
    return x,y,m,2


def adjacent(added):
    def recurse(prefix):
        if len(prefix)==len(added):
            yield tuple(prefix)
            return
        x=added[len(prefix)][2]
        prev=added[len(prefix)-1][2]
        f=prefix[-1]+(1 if x>prev else -1)
        if 1<=f<=5:
            yield from recurse(prefix+[f])
    for finger in range(1,6):
        yield from recurse([finger])


def check(r,g,rec):
    import keyaudit,substitution15,poly10,cadence9
    idx=r['slot']
    baseline=r['data'][44]
    info=dict(id=[r['panel'],r['index'],idx,g['rank']],role=g['degree'],
              shape=g['shape'],old_ok=r['old_ok'],additional=len(g['events'])-1)
    def stop(reason):
        return dict(info,first=reason)
    if g['degree']=='8':return stop('held pitch')
    if g['shape'] not in ('alternation','neighbor','closed_run'):return stop('open, leap or pair')
    if not r['same_grip']:return stop('grip')
    if baseline['omitted']:return stop('omitted')
    if baseline['prior']:return stop('prior')
    if baseline['action']!='base' or baseline['n']!=baseline['plain'] or baseline['n']!=2:
        return stop('busy')
    final=rec[44]
    rows=final['rows']
    chord=final['structure'][idx]
    s=SimpleNamespace(**dict(chord,degrees={int(k):v for k,v in chord['degrees'].items()}))
    start,end=map(lambda x:round(x*960),(s.t,s.t+s.d))
    probe=start+(end-start)//5
    assert not s.part and len(s.voicing)==3
    host,=[v for v in baseline['groups'] if v['rank']==g['rank']]
    h,=map(row,host['events'])
    a,b,p,_=h
    principal,=[n for n in rows if note(n)==h]
    if b>end or 'transfer' in principal:return stop('outgoing tie or transfer')
    anchor,=[v for v in rows if v['track']==2 and v['tick']<start<v['end']]
    assert anchor['pitch']%12==s.b%12 and p==g['pitch']
    support=[n for n in rows if n['tick']<end and start<n['end'] and
             note(n)!=h and n['track'] in (0,2)]
    assert len(support)==3 and {v['pitch'] for v in support}=={s.b,*s.voicing}-{p}
    old=[row(v) for v in g['events']]
    if old[-1][1]>end:return stop('earlier tie')
    added=[(x if j else a,y if j<len(old)-1 else b,m,hnd)
           for j,(x,y,m,hnd) in enumerate(old)]
    assert (added[0][0],added[-1][1],added[0][2],added[0][3])==h and added[-1][2]==p
    info['original_outer_ticks']=added==old
    if any(x>=y for x,y,m,hnd in added) or any(x[1]>y[0] for x,y in zip(added,added[1:])):
        return stop('host duration')
    tempo=final['tempo']
    time=keyaudit.clock(tempo)
    t=max([a]+[v['tick'] for v in support])
    if t>probe or added[0][1]<=probe or time(added[0][1])-time(t)<150*UNIT:
        return stop('settling time')
    if time(b)-time(added[-1][0])<100*UNIT:
        return stop('return duration')
    if any(n['end']<=added[-1][0] for n in support):
        return stop('support ends')
    scale=poly10.scale(s,p)
    steps=0
    for oldkey,nextkey in zip(added,added[1:]):
        aux=nextkey[2]
        steps+=1 if aux>oldkey[2] else -1
        if scale.get(steps)!=aux or aux%12 in cadence9.excluded(s):
            return stop('spelling')
        if aux!=p and aux%12 in s.pcs:return stop('chord member')
        keys=[aux if x==p else x for x in s.voicing]
        if keys!=sorted(set(keys)) or keys[-1]-keys[0]>12 or not max(s.b+1,35)<=aux<=84:
            return stop('crossing')
    kept=[n for n in rows if note(n)!=h]
    notes=sorted([note(n) for n in kept]+added)
    original=[n for n in rec[42]['rows'] if note(n) in old]
    assert len(original)==len(added)
    assert keyaudit.scan([note(n) for n in rows],tempo,960)['passed']
    if not keyaudit.scan(notes,tempo,960)['passed']:return stop('keys')
    def verify(fingers,alternate=None):
        line=[dict(tick=x,end=y,pitch=m,track=2,hand='R',finger=f)
              for (x,y,m,_),f in zip(added,fingers,strict=True)]
        assert [note(v) for v in line]==added
        fixed=kept if alternate is None else [
            dict(v,finger=alternate) if v is anchor else v for v in kept]
        return substitution15.verify(notes,tempo,960,sorted(fixed+line,key=note))
    old_fingers=tuple(r['finger'] for r in sorted(original,key=note))
    same=all('transfer' not in n for n in original) and verify(old_fingers)
    options=[f for f in adjacent(added) if verify(f)]
    test=[]
    if not options and not same and 'transfer' not in anchor:
        for alt in range(1,6):
            if alt==anchor['finger']:continue
            for path in adjacent(added):
                if verify(path,alt):
                    test.append(dict(finger=alt,adjacent=path))
    if not options and not same:
        # Follow-up only. Keep the exact contacts, free the upper fingers at
        # planning time, then verify with every original lower finger.
        trial=substitution15.solve(notes,tempo,960)
        witness=[v for v in trial['assignments'] if v['track']==2]+[v for v in kept if v['track']!=2]
        valid=trial['passed'] and substitution15.verify(notes,tempo,960,witness)
        info['diagnostic_free_hand']=dict(passed=valid)
        if valid:
            by={note(v):v for v in witness}
            changes=[v for v in kept if v!=by[note(v)]]
            assert all(v['track']==2 for v in changes)
            info['diagnostic_free_hand'].update(held=by[note(anchor)]['finger'],
                path=[by[x]['finger'] for x in added],
                other_changes=len(changes),earlier=sum(v['tick']<start for v in changes),
                earliest=min((v['tick'] for v in changes),default=None))
    info['held_finger']=anchor['finger']
    info['diagnostic_reassign_held']=test
    same_ends=[f for f in options if f[0]==f[-1]==principal['finger']]
    info.update(source_fingers=old_fingers if same else None,host_finger=principal['finger'],
                adjacent=options,same_ends=same_ends,
                host=p,path=[m for _,_,m,_ in added],
                before_ms=round((time(added[0][1])-time(t))/UNIT,3),
                return_ms=round((time(b)-time(added[-1][0]))/UNIT,3))
    return stop('fits' if same or options else 'fingers')


def main():
    slots=[r for r in anatomy.sequence() if r['role']=='arrival']
    locked={(name,i):rec for name,i,_,rec in panels()}
    install(44)
    import keyaudit,substitution15
    for records in locked.values():
        r=records[44]
        assert substitution15.verify(sorted(map(note,r['rows'])),r['tempo'],960,r['rows'])
    checks=[check(r,g,locked[r['panel'],r['index']]) for r in slots
            for g in r['data'][42]['groups'] if len(g['events'])>=2]
    result={}
    for panel in ('unseen','transfer'):
        rows=[v for v in checks if v['id'][0]==panel]
        result[panel]=dict(count=len(rows),first=Counter(v['first'] for v in rows),
            fits=[v for v in rows if v['first']=='fits'],
            fingers=[v for v in rows if v['first']=='fingers'])
        print(panel,result[panel])
    (OUT/'fixed.json').write_text(json.dumps(checks,allow_nan=False,indent=1)+'\n')
    (HERE/'fixed.json').write_text(json.dumps(result,allow_nan=False,indent=1)+'\n')


if __name__=='__main__':
    assert __debug__ and sys.dont_write_bytecode
    main()
