"""MR09, optional early shake extended by a complete scored cadence.

Run in a fresh process from the checkout. Use --audio to render passing changes.
The MR07 control owns the initial key strikes and the arriving voice.
"""
import sys
from collections import Counter
from contextlib import contextmanager
import passaggi
from closing_roles import options as routes
import through_live as t
from schulenberg_free import ENGINE, ROOT

c=t.c
LIVE=passaggi.OUT/'live'


def cadences():
    return {(r['book'],r['id']):r for r in passaggi.trained()['corpus']
            if r['purpose']=='cadence'}


def permissible(slot,arrival,dest,keys,steps):
    blocked=c.cadence9.excluded(slot)
    # Same physical key can spell the raised sixth below a minor tonic
    # or a lowered third of the departing chord. Only allow the former
    # when its staff position is a second above the departing bass.
    major_dominant=(slot.b+5)%12==dest%12 and slot.degrees.get(3)==(dest-1)%12
    raised=major_dominant and slot.text=='#3' and arrival.degrees.get(3)==(dest+3)%12
    for q,step in zip(keys,steps,strict=True):
        if q%12 in blocked:
            if not (raised and step==-2 and q==dest-3 and (q-slot.b)%12==2):
                return False
    return True


def place(p,i,events):
    line=p.log[-1]
    h=line.get('close07')
    if not h or h.get('result')!='played' or h['role']!='approach':return events
    e=p.env
    trial=line['attempt09']=dict(status='abstained',slot=i,reason='unprotected resolution')
    if h['arrival']!=i+1 or i+1>=len(e.sl):return events
    rank=line['rank']
    at=h['onsets']
    keys=h['keys']
    slot=e.sl[i]
    src=keys[-1]
    dest=e.path[i+1][rank]
    if (src not in e.leave[i] or dest not in e.enter[i+1] or dest in e.carry[i+1] or
        src!=e.path[i][rank] or src!=dest-1 or src!=keys[0] or h['end']!=p.b or
        ('cantizans',rank,src,dest) not in c.cadence9.motions(slot,e.sl[i+1],e.path[i],e.path[i+1])):
        return events
    kb=p.kb
    span=kb.sec(p.b-at[-1])
    sources=cadences()
    options=routes("close",trill=True,tonic=dest,start=-1,span=span,register=(48,84))
    old=[idx for idx,n in enumerate(events) if n[:5]==(at[-1],p.b,src,'R','close07')]
    assert len(old)==1
    pos=old[0]
    dropped=Counter()
    trial.update(reason='no feasible route',seconds=span,candidates=len(options),rejected=dropped)
    held=[(n['a'],n['u'],n['m']) for n in kb.notes if n['u']>at[-1]]
    occupied=held+[(a,b,m) for j,(a,b,m,*_) in enumerate(events) if j!=pos]
    for order,opt in enumerate(options):
        # The next slot owns the arrival. A figure that needs later
        # attacks must wait for a player that can preserve them too.
        row=sources[opt['book'],opt['id']]
        if row['tail']:
            dropped['post_arrival']+=1
            continue
        path=opt['pitches']
        if path[0]!=src or path[-2:]!=[src,dest]:
            dropped['endpoints']+=1
            continue
        if min(path)<=slot.b or not permissible(slot,e.sl[i+1],dest,path,opt['path']):
            dropped['figure']+=1
            continue
        # The retrieval map uses minor tonic spelling. Never add a minor
        # third or its other inflection against the upcoming written third.
        if any((q-dest)%12 in (3,4) and q%12!=e.sl[i+1].degrees.get(3) for q in path):
            dropped['third']+=1
            continue
        ticks=[at[-1]+kb.ticks(dt) for dt in opt['seconds']]
        assert ticks[0]==at[-1] and ticks[-1]==p.b
        extension=[(a,b if b==p.b else b-kb.ticks(.014),q,'R','close07',q==src)
            for q,a,b in zip(path[:-1],ticks[:-1],ticks[1:],strict=True)]
        if any(k==q and x<b and a<y for a,b,q,*_ in extension for x,y,k in occupied):
            dropped['occupied']+=1
            continue
        # Use the project's brief contact range for unfigured pitches.
        if any(q%12 not in slot.pcs and kb.sec(b-a)>.200 for a,b,q,*_ in extension):
            dropped['long_nonchord']+=1
            continue
        replacement=events[:pos]+extension+events[pos+1:]
        if not c.grips04.feasible(p,i,replacement):
            dropped['keyboard']+=1
            continue
        onsets=at[:-1]+ticks[:-1]
        pitches=keys[:-1]+path[:-1]
        trial.update(status='played',reason='first feasible',index=order,
                     raised_sixth=sorted(set(q for q in path if q%12 in c.cadence9.excluded(slot))))
        line['clausula09']=dict(slot=i,boundary=p.b,rank=rank,source=src,destination=dest,
            earlier=at,earlier_keys=keys,onsets=onsets,keys=pitches,extension=extension,
            source_choice=opt,held_at_start=held)
        h.update(onsets=onsets,keys=pitches)
        line.update(onsets=onsets,keys=pitches,steps=line['steps'][:-1]+[x+1 for x in opt['path'][:-1]])
        return replacement
    return events


def verify(p,data,prior,uid,proof):
    ns,tm,q=t.keyaudit.decode(data)
    es,et,eq=t.keyaudit.decode(prior)
    assert q==eq==960
    tick=t.keyaudit.clock(tm)
    ms=lambda x:tick(x)/q/1000
    by={(a,m):b for a,b,m,h in ns if h==2}
    assert not proof['alerts']
    proof['attempts']=[l['attempt09'] for l in p['voicelines'] if 'attempt09' in l]
    proof['model']=t.digest((passaggi.OUT/'rules-model.json').read_bytes())
    sources=cadences()
    proof['cadences']=dict(rows=len(sources),excluded_tails=sorted(
        row['id'] for row in sources.values() if row['tail']))
    proof['prior']=t.digest(prior)
    checks=proof['joined']=[]
    for line in p['voicelines']:
        if 'clausula09' not in line:continue
        h=line['clausula09']
        a=h['onsets'];m=h['keys'];dst=h['destination'];end=h['boundary']
        assert m[:len(h['earlier'])]==h['earlier_keys'] and a[:len(h['earlier'])]==h['earlier']
        assert p['structure'][h['slot']+1]['voicing'][h['rank']]==dst
        assert line['heard20']['attacks']>=len(m)
        # Verify every physical onset, all new releases, the protected
        # penultimate key exactly up at the boundary, and the next attack.
        actual=[(x,by[x,k],k) for x,k in zip(a+[end],m+[dst],strict=True)]
        opt=h['source_choice']
        row=sources[opt['book'],opt['id']]
        assert opt['purpose']=='cadence' and not row['tail'] and row['path']==opt['path']
        assert [k for _,_,k in actual[len(h['earlier'])-1:]]==opt['pitches']
        assert len(opt['pitches'])==len(row['reference'])==row['arrival']+1
        assert actual[-2][1]==end and actual[-1][1]>end
        assert all(by[x,k]==u for x,u,k,*_ in h['extension'])
        assert all(any(a==x and pitch==k and b>=min(u,end) for a,b,pitch,_ in ns)
                   for x,u,k in h['held_at_start'])
        stamp=lambda z:round(.13+ms(z)/1000,5)
        checks.append(dict(**h,actual=actual,attack_seconds=[stamp(x) for x,y,k in actual],
            arrival_time=stamp(end),join_time=stamp(h['earlier'][-1]),
            previous_ms=round(ms(end)-ms(h['earlier'][-1]),1),final_ms=round(ms(end)-ms(a[-1]),1),
            other_held=[k for x,u,k,l in ns if l==2 and x<end<u]))
    if checks:
        first=checks[0]
        shared=first['earlier'][-1]
        assert [n for n in es if n[0]<shared]==[n for n in ns if n[0]<shared]
        assert [u for u in et if u[0]<first['boundary']]==[u for u in tm if u[0]<first['boundary']]
        assert (shared,first['boundary'],first['source'],2) in es
        assert data!=prior
    else:
        assert data==prior
    report=t.figcheck.check(p['written'],p['sig'],p['events'],.01)
    assert not report['misses'] and report['bass']['pitches_and_onsets_match']
    assert c.figures.read(p['written'],p['key'],p['meter'])['length']==p['length']
    if uid=='51c':
        held=[]
        for i,s in enumerate(p['structure']):
            if s['text']!='4':continue
            x=round(s['t']*q);y=round((s['t']+s['d'])*q)
            matches=[(k,n) for (u,k),v in by.items() if u<x and v==y and k%12==s['degrees'][4]
                for a,n in by if a==y and k-n in (1,2) and n%12==p['structure'][i+1]['degrees'][3]]
            assert matches
            held.append(matches[0])
        assert len(held)==14
        proof['held']=held


def audio(uid):
    import acoustics11,sound,record,numpy as np
    from instrument import render as r
    path=LIVE/uid
    p=t.read(path/'performance.json')
    data=(path/'piece.mid').read_bytes()
    assert t.assess10.encode(p)==data
    r.HERE=ROOT/'local/pretrain/round-009/audio-player/instrument'
    assert (r.HERE/'samples.json').read_bytes()==(ENGINE/'instrument/samples.json').read_bytes()
    p['registration']=dict(rank='8',from_event=0)
    assert not any(acoustics11.registered(p))
    _,sec=record.clock(p)
    stop=r.frames(sec(p['length'])+1.8)
    x=np.zeros((stop+r.frames(.65),2),dtype=np.float32)
    for n in p['actions']:
        a,b=[r.frames(.13+sec(n[key])) for key in ('on','end')]
        m=n['m']
        for s,z in [(a,r.voice('harpsichord',m,b-a)),(b,.36*r.sample('release',m))]:
            take=min(len(z),len(x)-s)
            x[s:s+take]+=z[:take]
    x=sound.room(x[:stop])
    x[-r.frames(.22):]*=np.linspace(1,0,r.frames(.22))[:,None]
    loud,peak=r.meter(x)
    x*=10**(min(-19.8-loud,-2.4-peak)/20)
    argv,buf=r.audio(x)
    file=path/'full.mp3'
    r.ff('-v','error','-y',*argv,'-map_metadata','-1','-fflags','+bitexact','-flags:a',
         '+bitexact','-b:a','256k',str(file),data=buf)
    raw=r.ff('-v','error','-i',str(file),'-ar',str(r.SR),'-ac','2','-f','f32le','-')[0]
    decoded=np.frombuffer(raw,dtype='<f4').reshape(-1,2)
    assert len(decoded)==len(x) and np.max(np.abs(decoded))<1 and np.isfinite(decoded).all()
    t.save(path/'audio.json',dict(seconds=stop/r.SR,registration=p['registration'],
        midi=t.digest(data),mp3=t.digest(file.read_bytes()),decoded_lufs_and_peak_dbtp=r.meter(decoded)))
    print('Rendered',uid,stop/r.SR,flush=True)


@contextmanager
def installed():
    old=t.OUT,t.place,t.verify
    try:
        t.OUT,t.place,t.verify=passaggi.OUT,place,verify
        yield
    finally:
        t.OUT,t.place,t.verify=old


if __name__=='__main__':
    if '--audio-only' not in sys.argv:
        with installed():t.main()
    if '--audio' in sys.argv or '--audio-only' in sys.argv:
        for uid,check in t.read(LIVE/'summary.json').items():
            if check['passed'] and check['changed']:audio(uid)
