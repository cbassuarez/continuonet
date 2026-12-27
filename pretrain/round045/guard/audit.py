"""Reconstruct a selected R045 route from R044's own source rows and clocks."""
from collections import Counter
from math import ceil

UNIT=960000


def contact(n):
    return n['tick'],n['end'],n['pitch'],n['track']


def action(n):
    return round(960*n['on']),round(960*n['end']),n['m'],0 if n['bass'] else 2 if n['hand']=='R' else 1


def elapsed(tempo,x,y):
    # Exact integer microseconds times PPQ, including tempo changes.
    return sum(max(0,min(y,b)-max(x,a))*speed for (a,speed),(b,_) in
               zip(tempo,tempo[1:]+[[y,0]]))


def directions(d):
    notes=d['notes']
    result=[]
    for entry in d['cadential']['cadences']:
        i,j=entry['approach'],entry['arrival']
        x,y=[d['structure'][k] for k in (i,j)]
        t=round(960*y['t'])
        for label,k,m,n in entry['motions']:
            assert x['voicing'][k]==m and y['voicing'][k]==n
            assert any(h==2 and p==m and b==t for a,b,p,h in notes)
            assert any(h==2 and p==n and a==t for a,b,p,h in notes)
            result.append([i,j,label,k,m,n,t])
    return result


def sevenths(d):
    slots=d['structure']
    total=0
    for i,(a,b) in enumerate(zip(slots,slots[1:])):
        if set(a['degrees'])!={'7','6','3'} or set(b['degrees'])!={'8','5','3'}:continue
        root=b['b']%12
        if a['b']!=b['b']+1 or root!=a['degrees']['7']:continue
        start,t,z=[round(960*q) for q in (a['t'],b['t'],b['t']+b['d'])]
        third=(b['degrees']['3']-root)%12
        assert third in (3,4)
        assert all(any(h==0 and u==x and key==pitch for u,v,key,h in d['notes'])
                   for x,pitch in ((start,a['b']),(t,b['b'])))
        def cov(p,x,y):
            return sum(max(0,min(y,v)-max(x,u)) for u,v,key,h in d['notes'] if h==2 and key==p)
        for m,n in zip(a['voicing'],b['voicing'],strict=True):
            assert n-m=={0:0,5:third-5,10:-3}[(m-root)%12]
            if m==n:
                assert sum(u<t<v for u,v,key,h in d['notes'] if key==m and h==2)==1
            else:
                assert 5*cov(m,start,t)>=t-start and 5*cov(n,t,z)>=z-t
        at=t+(z-t)//5
        active={(m-root)%12 for x,y,m,h in d['notes'] if x<=at<y and h==2}
        assert third in active and 7-third not in active
        total+=1
    assert total>0
    return total


def verify(base,draft,q):
    log=q['turn']
    assert log['reference']==base['midi'] and log['draft']==draft['midi']
    assert base['midi']!=q['midi']
    for key in ('tempo','cadential','structure','counterpoint','header','omit'):
        assert base[key]==q[key],key
    i,k,old,j=map(log.get,('slot','rank','source_rank','position'))
    assert i not in q['omit'] and i>0
    s=q['structure'][i]
    grip=s['voicing']
    role=log['role']
    assert role in (3,5)
    home=grip[k]
    origin=draft['structure'][i]['voicing'][old]
    assert s['degrees'][str(role)]==home%12==origin%12
    assert log['octave']==home-origin and (home-origin)%12==0
    strikes=draft['voices'][i]['strikes'][old]
    old3=strikes[j:j+3]
    assert len(strikes)==log['count'] and log['original']==old3 and len(old3)==3 and j>=0
    assert old3[0][0]==old3[2][0]==origin
    diff=old3[1][0]-origin
    assert abs(diff) in (1,2) and log['steps']==[0,1 if diff>0 else -1,0]
    keys=[(a,b,m,2) for m,a,b in old3]
    actual={action(n):n for n in draft['actions'] if n['hand']=='R' and n['i']==i}
    assert all(key in actual and list(key) in draft['notes'] for key in keys)
    assert any(actual[n]['kind'] not in ('place','resolution','spread') for n in keys)
    changes=[tuple(n) for n in log['notes']]
    (a,u,m),(x,y,n),(v,b,r)=changes
    assert m==r==home and n==home+diff and a<u<=x<y<=v<b
    assert n%12 not in s['pcs'] and n%12!=(2*s['b']+7-s['degrees']['3'])%12
    step=[n if pitch==home else pitch for pitch in grip]
    assert step==sorted(set(step)) and step[-1]-step[0]<=12
    host,=[f for f in base['rows'] if contact(f)==(a,b,home,2)]
    assert host['finger']==log['previous'] and 'transfer' not in host
    added=[(*entry,2) for entry in changes]
    path=[f for f in q['rows'] if contact(f) in added]
    assert len(path)==3 and all('transfer' not in f for f in path)
    fingers=[f['finger'] for f in sorted(path,key=contact)]
    assert fingers==log['fingers'] and all(diff*(fingers[1]-f)>0 for f in fingers[::2])
    assert sorted([v for v in q['rows'] if contact(v) not in added],key=contact)==sorted(
        [v for v in base['rows'] if v!=host],key=contact)
    assert [z for z in q['actions'] if action(z) not in added]==[
        z for z in base['actions'] if action(z)!=contact(host)]
    assert Counter(action(z) for z in q['actions'])==Counter(map(tuple,q['notes']))
    assert Counter(map(contact,q['rows']))==Counter(map(tuple,q['notes']))
    line=q['voices'][i]
    assert line['strikes'][k]==[[p,t,w] for t,w,p in changes]
    assert line['heard41']['rank']==k and line['heard41']['steps']==log['steps']
    assert line['heard20']['attacks']==4 and line['heard20']['voice']==k
    assert [v['line']['voices'] for v in q['labels'] if
            (v['start'],v['stop'],v['pitch'],v['track']) in added]==[['v'+str(k)]]*3
    t,z=[round(960*d) for d in (s['t'],s['t']+s['d'])]
    probe=t+(z-t)//5
    assert t<=a<=probe<u and b<=z
    root,=[p for p in grip if p%12==s['b']%12]
    assert sum(m==root and h==2 and x<t<y for x,y,m,h in q['notes'])==1
    others=[entry for entry in q['notes'] if entry[3] in (0,2) and entry[0]<z and entry[1]>t
            and tuple(entry) not in added]
    assert len(others)==3 and {entry[2] for entry in others}=={s['b'],*grip}-{home}
    assert all(entry[0]<=probe<v<entry[1] for entry in others)
    assert any(entry[0]==t and entry[3]==0 and entry[2]==s['b'] for entry in others)
    start=max([a]+[entry[0] for entry in others])
    stop=min(entry[1] for entry in others)
    tempo=q['tempo']
    rate=elapsed(tempo,t,t+1)
    assert rate>0 and elapsed(tempo,t,z)==rate*(z-t)
    assert elapsed(tempo,start,u)>=150*UNIT and elapsed(tempo,v,b)>=100*UNIT
    shift=log['shift']
    assert 4*abs(shift)<=z-t
    assert [u,x,y,v]==[s+shift for s in (keys[0][1],keys[1][0],keys[1][1],keys[2][0])]
    low=max(probe+1,start+ceil(150*UNIT/rate))-keys[0][1]
    high=min(stop-1,b-ceil(100*UNIT/rate))-keys[2][0]
    assert low<=high and shift==max(low,min(0,high))
    assert directions(q)==directions(base) and sevenths(base)==sevenths(q)
    return dict(midi=q['midi'],draft=draft['midi'],baseline=base['midi'],slot=i,role=role,
                old_rank=old,rank=k,octave=home-origin,offset=j,length=len(strikes),
                widths_ticks=[x-u,y-x,v-y],shift=shift,
                auxiliary_ms=[round(elapsed(draft['tempo'],keys[1][0],keys[1][1])/UNIT,3),
                              round(elapsed(tempo,x,y)/UNIT,3)],
                settled_ms=round(elapsed(tempo,start,u)/UNIT,3),
                final_ms=round(elapsed(tempo,v,b)/UNIT,3),fingers=fingers,previous=host['finger'],
                nonturn=len(q['rows'])-3,transfers=sum('transfer' in f for f in q['rows']),
                directions=directions(q),sevenths=sevenths(q))
