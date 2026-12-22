"""Timing-only replay of MR09 after feedback altered later pulses in the live arm."""
from copy import deepcopy
import sys,math
import numpy as np
from pathlib import Path
from division_clock import shape
from division_player import windows
from division_live import OUT,LIVE,parent,read,save,validate,assess10,keyaudit,digest,record
from schulenberg_free import substitution15,ROOT


def delta(p,model,idx):
    r=p['voicelines'][idx]
    if r.get('type')!='diminution' or 'close07' in r or r.get('twice') or r.get('retrieved'):return None
    if any(idx in (a['arrival'],a['approach']) for a in p['cadence_pairs']):return None
    if r['timing'].get('unequal'):return None
    keys=r['keys'];ts=r['onsets']
    sec=record.clock(p)[1]
    # This source interval occupies one bass slot at a single local tempo.
    stamp=lambda t:sec(t/960)
    speed=(stamp(ts[-1])-stamp(ts[0]))/(ts[-1]-ts[0])
    head=r['timing'].get('feather',{}).get('active_start',0)
    w=r['score']['written_ticks']
    for j,k in windows(keys,ts,w,lambda d:d*speed,head):
        if not all(abs(stamp(t)-stamp(ts[j])-(t-ts[j])*speed)<1e-5 for t in ts[j:k+1]):continue
        base=ts[j:k+1];ps=keys[j:k+1]
        gaps=shape(model,ps,stamp(base[-1])-stamp(base[0]))
        at=[base[0]+round(t/speed) for t in np.cumsum([0.,*gaps])]
        assert at[-1]==base[-1]
        yield dict(slot=idx,prior=base,played=at,keys=ps,range=[j,k],seconds=.13+stamp(base[0]),
                   until=.13+stamp(base[-1]),max_ms=max(abs(a-b)*speed*1000 for a,b in zip(at,base)))


def project(src,proposal):
    p=deepcopy(src)
    r=proposal
    ns={(round(a['on']*960),a['m']):a for a in p['actions'] if a['hand']=='R'}
    old=r['prior'];new=r['played']
    for j,m in enumerate(r['keys'][:-1]):
        a=ns[old[j],m]
        assert a['i']==r['slot'] and a['kind'].startswith('diminution')
        gap=old[j+1]-round(a['end']*960)
        assert gap>=0
        a.update(on=new[j]/960,end=(new[j+1]-gap)/960)
        assert a['end']>a['on']
    p['actions'].sort(key=lambda n:n['on'])
    p['events']=[[a['m'],a['on'],a['end']-a['on'],int(a['bass'])] for a in p['actions']]
    return p


def test(p,uid):
    d=assess10.encode(p)
    ns,tm,q=keyaudit.decode(d)
    assert keyaudit.scan(ns,tm,q)['passed']
    plan=substitution15.solve(ns,tm,q)
    assert plan['passed']
    p['fingering']['assignments']=plan['assignments']
    proof={}
    validate(uid,p,d,proof)
    assert not proof['alerts']
    return d,proof


def pair_audio(dst,old,p):
    # Same rank, tempo, instrument, gain, room, and unaltered clock for both.
    import acoustics11,sound
    from instrument import render as rr
    rr.HERE=ROOT/'local/pretrain/round-009/audio-player/instrument'
    def take(src):
        src=dict(src,registration=dict(rank='8',from_event=0))
        assert not any(acoustics11.registered(src))
        _,sec=record.clock(src)
        x=np.zeros((rr.frames(sec(src['length'])+2.45),2),dtype=np.float32)
        for n in src['actions']:
            a,b=[rr.frames(.13+sec(n[k])) for k in ('on','end')]
            m=n['m']
            for s,z in [(a,rr.voice('harpsichord',m,b-a)),(b,.36*rr.sample('release',m))]:
                size=min(len(x)-s,len(z));x[s:s+size]+=z[:size]
        x=sound.room(x[:rr.frames(sec(src['length'])+1.8)])
        x[-rr.frames(.22):]*=np.linspace(1,0,rr.frames(.22))[:,None]
        return x
    pair=[take(v) for v in (old,p)]
    scale=10**(min(min(-19.8-l,-2.4-z)for l,z in map(rr.meter,pair))/20)
    change=np.where(np.max(abs(pair[0]-pair[1]),axis=1)>1e-5)[0]
    assert len(change)
    info=dict(delta_start=change[0]/rr.SR,seconds=len(pair[0])/rr.SR,common_gain=scale)
    for name,x in zip(['reference','trained'],pair):
        args,buf=rr.audio(x*scale)
        dest=dst/(name+'.mp3')
        rr.ff('-v','error','-y',*args,'-map_metadata','-1','-b:a','256k',str(dest),data=buf)
        info[name]=dict(meter=rr.meter(x*scale),sha=digest(dest.read_bytes()))
    return info


def main():
    model=read(OUT/'clock.json')
    result={}
    for uid in ['36','44','45','312','38','51c']:
        src=parent.LIVE/uid
        output=OUT/'replay'/uid;output.mkdir(parents=True,exist_ok=True)
        old=read(src/'performance.json')
        d=(src/'piece.mid').read_bytes()
        assert assess10.encode(old)==d
        p=old
        accepted=[];blocked=[]
        for idx in range(len(p['voicelines'])):
            for row in delta(old,model,idx):
                try:
                    candidate=project(p,row)
                    test(candidate,uid)
                except (ValueError,KeyError,AssertionError) as exc:
                    blocked.append(dict(**row,reason=str(exc)[:300] or 'physical or figure check'))
                    continue
                p=candidate;accepted.append(row)
                break
        p=deepcopy(p)
        data,checks=test(p,uid)
        left,lt,q=keyaudit.decode(d);right,rt,_=keyaudit.decode(data)
        assert lt==rt
        assert (d==data)==(not accepted)
        # Require every other MIDI note interval, not just protected bass attacks.
        prior={(a,m)for r in accepted for a,m in zip(r['prior'][:-1],r['keys'][:-1])}
        played={(a,m)for r in accepted for a,m in zip(r['played'][:-1],r['keys'][:-1])}
        outside=lambda seq,inside:[n for n in seq if n[3]!=2 or (n[0],n[2]) not in inside]
        assert outside(left,prior)==outside(right,played)
        for r in accepted:
            assert r['played'][0]==r['prior'][0] and r['played'][-1]==r['prior'][-1]
            assert all(any(n[0]==t and n[2]==k and n[3]==2 for n in right)
                       for t,k in zip(r['played'],r['keys'],strict=True))
        rec=result[uid]=dict(runs=accepted,blocked=blocked,identical_other_notes=True,identical_tempo=True,
                             reference=digest(d),midi=digest(data))
        (output/'piece.mid').write_bytes(data)
        save(output/'audit.json',dict(**rec,checks=checks))
        # Keep the MR09 planner log as provenance only. Sounding events are separate.
        save(output/'performance.json',{k:p[k] for k in ('title','expanded','meter','bass','sig','length','actions',
                                    'trajectory','events','fingering','instrument','key')})
        print(uid,'passed',[(g['slot'],round(g['max_ms'],1)) for g in accepted],len(blocked),flush=True)
        if accepted and '--audio' in sys.argv:rec['audio']=pair_audio(output,old,p)
        save(OUT/'replay/summary.json',result)


if __name__=='__main__':main()
