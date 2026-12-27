"""Independent R038 contact audit, imported only after entering an R036 process."""
from types import SimpleNamespace
from hashlib import sha256

import assess10
import cadence9
import keyaudit
import legacy06
import mr09
import poly10
import substitution15
from instrument import render
from r022.cadence import policy
from r022.movement import movement22
from r024.voices import voices24
from r024.ledger24 import canonical
from r024.physical.physical24 import analyze
from r024.strokes import strokes24

PPQ=960
UNIT=PPQ*1000


class Invalid(ValueError):
    pass


def need(value, message):
    if not value:
        raise Invalid(message)


def key(r):
    return r['tick'],r['end'],r['pitch'],r['track']


def hands(q):
    return {key(r):r for r in q['fingering']['assignments']}


def actions(p):
    return {(round(n['on']*PPQ),round(n['end']*PPQ),n['m'],0 if n['bass'] else 2 if n['hand']=='R' else 1):n
            for n in p['actions']}


def original(p):
    return p['round024']['details'].get('approaches',[])


def physical(p,data,*,baseline=None):
    """R036 reconstructs all contacts, coverage checks and directed obligations."""
    decoded=ns,tempo,ppq=keyaudit.decode(data)
    need(ppq==PPQ and keyaudit.scan(*decoded)['passed'],'key reset')
    need(len(ns)==len(set(ns)) and sorted(actions(p))==ns,'actions')
    need(sorted(hands(p))==ns and substitution15.verify(*decoded,p['fingering']['assignments']),'finger witness')
    need(p['events']==strokes24._event_rows(p),'events')
    need(canonical(render.tuning(n['m'] for n in p['actions']))==canonical(p['temperament']),'tuning')
    need(assess10.encode(p)==data==legacy06.encode(p),'MIDI identity')
    digest=sha256(data).hexdigest()
    need(p['round024']['sha256']==p['mr06']['midi']==digest,'MIDI stamp')
    checks=strokes24._validate(p,data)
    need(canonical(checks)==canonical(p['mr06']['checks']),'MR06 checks')
    need(canonical(mr09.verify(p,decoded))==canonical(p['mr09']['joined']),'MR09 obligations')
    need(not p['counterpoint']['unprepared'] and not p['counterpoint']['parallels'],'counterpoint')
    need(not analyze(p,decoded)['summary']['unresolved_exact'],'directed obligations')
    need(canonical(movement22.trace(p,model='recent',quantized=False))==
         canonical(p['round024']['movement']),'stale movement')
    if baseline is not None:
        prior,now=voices24.audit(baseline),voices24.audit(p)
        need(all(prior[k]==now[k] for k in ('warnings','unresolved')),'unresolved voice')
        marks={r['event']:r['degree'] for r in original(baseline)}
        rows=policy.inspect(p,marks)
        need({r['event'] for r in rows}==set(marks),'missing marked joins')
        for r in rows:
            need(not r['faults'],'marked motion')
            if r['family']=='retained-seventh':
                locked=[l['start'] for l in r['lines'] if l['fixed']]
                need(len(locked)==1 and any(a<r['join']<b and m==locked[0] and h==2
                    for a,b,m,h in ns),'held octave')
    return decoded


def locks(p,q,old,new):
    for k in ('seed','key','sig','expanded','bass','instrument','registration','tuning','time_signature',
              'meter','length','structure','counterpoint','cadential','right','timing_mode','bpm'):
        need(p.get(k)==q.get(k),'changed '+k)
    for k in ('school','style','florid','allocation','omit','clauses'):
        need(p['round024'].get(k)==q['round024'].get(k),'changed '+k)
    need(old[1:]==new[1:],'clock')
    need([a['mpb'] for a in p['trajectory']]==[a['mpb'] for a in q['trajectory']],'trajectory')


def changed(p,q,old,new,spec):
    """The status alone never identifies a playable insertion."""
    s=spec['slot']
    need(0<s<len(p['structure'])-1 and spec['group']!='protected','protected')
    need(s not in p['round024']['omit'] and s not in q['round024']['omit'],'omitted')
    a,b=p['structure'][s-1:s+1]
    need(set(a['degrees'])=={7,6,3} and set(b['degrees'])=={8,5,3} and
         not a['part'] and not b['part'] and a['event']+1==b['event'],'figure')
    literal=policy.target(p['key'],a,b,True)
    need(literal and literal['family']=='retained-seventh','target')
    need(not any(h['start']<=b['t']<h['arrival'] for h in p['cadential']['hemiolas']),'hemiola')
    need(not any(c['arrival']==s and c['kind']=='phrygian' for c in p['cadential']['cadences']),'direct close')
    line=p['voicelines'][s]
    need(line['action']=='base' and not line.get('prior') and
         not {'grip04','fork','mr04','handoff','clausula09','onsets'}&line.keys() and
         line.get('close07',{}).get('result')!='played','committed line')
    upper=list(b['voicing'])
    root=b['b']%12
    third=(b['degrees'][3]-root)%12
    need(third in (3,4) and b['degrees'][5]==(root+7)%12,'third or fifth')
    dest=[m+{0:0,5:third-5,10:-3}[(m-root)%12] for m in a['voicing']]
    need(upper==dest,'directed pitches')
    t,z=round(b['t']*PPQ),round((b['t']+b['d'])*PPQ)
    probe=t+(z-t)//5
    before,after=set(old[0]),set(new[0])
    carried=[n for n in before if n[3]==2 and n[0]<t<n[1]]
    need(len(carried)==1 and carried[0][2]%12==root and carried[0] in after,'common tone')
    bass=[n for n in before if n[3]==0 and n[0]==t and n[2]==b['b']]
    need(len(bass)==1 and bass[0] in after,'bass')
    fresh=[n for n in before if n[3]==2 and t<=n[0]<z]
    need(len(fresh)==2 and sorted(n[2] for n in carried+fresh)==upper,'fresh voices')
    need(all(n[0]<=probe<n[1] for n in carried+fresh+bass),'source at probe')
    need(all(any(x<=probe<y and m==pitch and h==2 for x,y,m,h in after) for pitch in upper),'early arrival')
    need(not any(h==2 and x<z and y>t and (m-root)%12==7-third for x,y,m,h in after),'opposite third')
    need({n for n in before if n[0]<t or n[3]!=2}=={n for n in after if n[0]<t or n[3]!=2},'earlier or left')
    need({n for n in before if n[0]>=z}=={n for n in after if n[0]>=z},'later')
    removed=before-after
    add=sorted(after-before)
    need(len(removed)==1 and len(add)==3 and all(n[3]==2 and t<=n[0]<n[1]<=z for n in add),'one host')
    host,=removed
    need(host in fresh and host[1]<=z and actions(p)[host]['through']==b['event'],'host or outgoing tie')
    x,h0,m,_=host
    (u,l,h1,_),(v,w,n,_),(r,e,h2,_)=add
    need((u,e,h1,h2)==(x,h0,m,m),'outer contacts')
    partner,=[o for o in fresh if o!=host]
    need(min(o[1] for o in carried+[partner]+bass)>r,'support through return')
    need(l>probe,'settled')
    direction=1 if n>m else -1
    ss=SimpleNamespace(**b)
    need(abs(n-m) in (1,2) and poly10.scale(ss,m,1).get(direction)==n and
         n%12 not in cadence9.excluded(ss) and n%12 not in b['pcs'],'diatonic step')
    voicing=[n if pitch==m else pitch for pitch in upper]
    need(voicing==sorted(set(voicing)) and voicing[-1]-voicing[0]<=12 and max(35,b['b']+1)<=n<=84,'voice order')
    time=keyaudit.clock(old[1])
    scale=time(t+1)-time(t)
    need(time(z)-time(t)==scale*(z-t),'tempo within slot')
    ms=lambda delay:round(delay*UNIT/scale)
    joint=max(o[0] for o in fresh)
    need(l==max(probe+1,t+round(.32*(z-t)),joint+ms(180)),'principal release')
    need((v-l,w-v,r-w)==(ms(14),ms(108),ms(14)) and e-r>=ms(170),'neighbor timing')
    a0,a1=hands(p),hands(q)
    need(sorted(a0)==old[0] and sorted(a1)==new[0],'assignment keys')
    need(all(a0[k]==a1[k] for k in before&after),'finger or transfer elsewhere')
    need('transfer' not in a0[host] and all('transfer' not in a1[k] for k in add),'host transfer')
    f=a0[host]['finger']
    need([a1[k]['finger'] for k in add]==[f,f+direction,f],'neighbor finger')
    olda,newa=actions(p),actions(q)
    need(all(olda[k]==newa[k] for k in before&after),'changed unrelated action')
    need(all(newa[k]['i']==s and newa[k]['event']==newa[k]['through']==b['event'] for k in add),'slot attribution')
    role=3 if m%12==b['degrees'][3] else 5
    return dict(role=role,sign=direction,fingers=[f,f+direction],notes=[list(o[:3]) for o in add],
                departure_ms=round((time(v)-time(t))/UNIT,3),host=host,
                held=carried[0],probe=probe,join=t,end=z,other=partner)



def heard(p,q,new,slot,result,host_rank):
    """Reconstruct attack labels from measured contacts, including beats spanning the cut."""
    import choice20,inflect13,meter12
    from statistics import median
    s=q['structure'][slot]
    t,z=result['join'],result['end']
    mpb=q['trajectory'][s['event']]['mpb']
    sec=lambda n:n*mpb/(1e6*PPQ)
    span=sec(z-t)
    now,old=(piece['voicelines'][slot] for piece in (q,p))
    for k in ('heard_beats','heard13','heard20','late_attack'):
        need(k not in old or k in now,'missing '+k)
    # Preserve the real chord insertion order when the two guides coincide.
    notes=[(n['m'],sec(round(n['on']*PPQ)-t),sec(min(z,round(n['end']*PPQ))-t))
           for n in q['actions'] if n['hand']=='R' and t<=round(n['on']*PPQ)<z]
    y,k,_=choice20.detected(notes,s['pcs'],s['b'],span)
    evidence=now['heard20']
    need((evidence['activity'],evidence['family'])==(y,k),'stale activity')
    if 'late_attack' in now:
        late=any(m>=48 and b-a>=.03 and max(.16,.25*span)<a<span-min(.08,.12*span)
                 for m,a,b in notes)
        need(now['late_attack']==late,'late attack')
    if 'heard13' in now:
        seq=now['heard13']
        pitches=[v[2] for v in result['notes']]
        onsets=[v[0] for v in result['notes']]
        gaps=[sec(b-a) for a,b in zip(onsets,onsets[1:])]
        core=[v for v in gaps if .055<=v<=.32]
        need(len(seq)==1 and seq[0]['keys']==pitches and seq[0]['rank']==host_rank,'stale heard13')
        need(seq[0]['direction']==-result['sign'] and seq[0]['shape']==inflect13.label((0,result['sign'],0)),
             'contour')
        need(abs(seq[0]['speed']-median(core))<1e-8 and len(seq[0]['gaps'])==2 and
             all(abs(x-y)<1e-8 for x,y in zip(gaps,seq[0]['gaps'])),'gesture timing')
    width=round(PPQ*meter12.pulse(q['meter']))
    attacks=[a for a,b,m,h in new[0] if h==2]
    for b,a in zip(p['voicelines'],q['voicelines'],strict=True):
        prior=b.get('heard_beats',[])
        current=a.get('heard_beats',[])
        need([v[0] for v in prior]==[v[0] for v in current],'missing beat')
        for beat,name,pos in current:
            if beat+width<=t or beat>=z:
                continue
            heard_pos=meter12.positions(attacks,beat,width)
            need(pos==heard_pos and name==meter12.NAMES[meter12.classify(pos)],'stale beat')


def check(p,data,q,trial,spec):
    old=keyaudit.decode(data)
    new=keyaudit.decode(trial)
    locks(p,q,old,new)
    trace=q['round024'].get('answer38',{})
    status=trace.get('status') if spec['slot'] is not None else 'ordinary'
    need(status in ('played','declined','ordinary'),'status')
    need((data!=trial)==(status=='played'),'status vs MIDI')
    if status!='played':
        need(p['actions']==q['actions'] and p['events']==q['events'] and hands(p)==hands(q),'unchanged take')
        physical(q,trial)
        return dict(status=status)
    result=changed(p,q,old,new,spec)
    physical(q,trial,baseline=p)
    result['midi']=sha256(trial).hexdigest()
    if spec['group']=='panel':
        need(any(all(result[k]==o[k] for k in ('notes','role','sign','fingers','midi'))
                 for o in spec['options']),'unseen R037 route')
    s=spec['slot']
    row=q['voicelines'][s]
    fresh=[(m,a,min(b,result['end'])) for a,b,m,h in new[0] if h==2 and result['join']<=a<result['end']]
    need(row.get('heard20',{}).get('attacks')==len(fresh),'stale heard20')
    actual=sorted(tuple(hit) for group in row['strikes'] for hit in group)
    need(actual==sorted(fresh),'stale host strikes')
    host_rank=q['structure'][s]['voicing'].index(result['host'][2])
    need(all(tuple(note) in row['voices'][host_rank] or note in row['voices'][host_rank]
             for note in ([m,a,b] for a,b,m in result['notes'])),'wrong host rank')
    if 'rank' in row:
        need(row['rank']==host_rank and list(zip(row['onsets'],row['keys']))==
             [(a,m) for a,b,m in result['notes']],'gesture attribution')
    need((row.get('close07') or {}).get('result')!='played','MR09 misattribution')
    heard(p,q,new,s,result,host_rank)
    return dict(status=status,**result)
