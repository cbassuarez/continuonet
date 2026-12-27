"""One editorial principal-neighbor-principal insertion at a time, offline only."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace
import json
import os
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LOCAL = ROOT/'local/round037/settled'
PLAYER = ROOT/'local/round036/player-cda27cae649a'
PPQ = 960
UNIT = PPQ * 1000
if not __debug__:
    raise RuntimeError('Run without -O')
for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS','MKL_NUM_THREADS'):
    os.environ[key]='1'


def digest(raw):
    return sha256(raw).hexdigest()


def pinned(path, expect):
    raw=(ROOT/path).read_bytes()
    assert digest(raw)==expect,path
    return json.loads(raw)


def sources():
    manifest=pinned(PLAYER/'r036/manifest.json','88a8436f0fa14ea7307d7c2110e26196c87476a2aa0b23147017de40a07188fb')
    for name,want in manifest['files'].items():
        assert digest((PLAYER/name).read_bytes())==want,name
    assert digest(PLAYER.with_suffix('.zip').read_bytes())=='1381c4849d4257bfe8f5f8aafb67e65f43bcc8429a8dae0976a691e6e0ebc8c6'
    src=pinned('pretrain/round036/replay.json','2b0cbd3ef6642461ac25b923842250d3bcd819e9244e392c695fa9f5d8083ce8')
    items=dict(exposed=pinned('pretrain/round028/frozen.json','30d2116f8686127803b78bfc7177e98c546b568567d79b1a411830e3af516d8a')['test'],
               fresh=pinned('pretrain/round035/transfer/panel.json','9b33154f27121ba284a8898546abf90b8acab0512e07e37d6d650c178c659651'))
    log=pinned('local/round036/activity.json','1af6893b408d6f4512ba6af138c494f36572241eee9ba2e7c0b871a5b312585d')
    targets=[r for r in log if r['base']['role']=='arrival' and r['base']['fault']]
    assert len(targets)==76 and len(src['changed'])==45
    for saved in src['changed']:
        group,k=saved['group'],saved['index']
        trials=[r for r in targets if (r['panel'],r['index'])==(group,k)]
        assert trials and all(r['earlier']['attacks']==2 and not r['earlier']['marked'] for r in trials)
        yield items[group][k]['cfg'],saved,trials


class Decline(Exception):
    pass


def need(ok,msg):
    if not ok:
        raise Decline(msg)


def ticks(note):
    return round(note['on']*PPQ),round(note['end']*PPQ)


def contact(a):
    return a['tick'],a['end'],a['pitch'],a['track']


def original(p,i,raw):
    import keyaudit
    s=p['structure'][i]
    t,z=[round(v*PPQ) for v in (s['t'],s['t']+s['d'])]
    check=t+(z-t)//5
    need(i not in p['round024']['omit'],'omitted')
    need(i+1<len(p['structure']) and not s['part'] and tuple(p['bass'][s['event']][1:3])==(s['t'],s['d']),'terminal or divided')
    need(not any(h['start']<=s['t']<h['arrival'] for h in p['cadential']['hemiolas']),'hemiola')
    need(not any(c['arrival']==i and c['kind']=='phrygian' for c in p['cadential']['cadences']),'marked close')
    approach=p['structure'][i-1]
    need(set(approach['degrees'])=={7,6,3} and set(s['degrees'])=={8,5,3},'figures')
    kept=p['voicelines'][i-1].get('reserved28')
    need(kept in s['voicing'] and kept%12==s['b']%12 and i-1 in p['round024']['ground28']['held'],'reservation')
    line=p['voicelines'][i]
    need(line['action']=='base' and not line.get('prior') and
         not {'grip04','fork','mr04','handoff','clausula09','onsets'}&line.keys() and
         line.get('close07',{}).get('result')!='played','committed line')
    sounding=[a for a in p['actions'] if ticks(a)[0]<z and ticks(a)[1]>t]
    right=[a for a in sounding if a['hand']=='R']
    fresh=[a for a in right if ticks(a)[0]>=t]
    held=[a for a in right if ticks(a)[0]<t]
    bass=[a for a in sounding if a['bass'] and ticks(a)[0]==t and a['m']==s['b']]
    need(len(held)==1 and held[0]['m']==kept and len(fresh)==2 and len(bass)==1,'two moving voices and one tie')
    need(all(a['i']==i and a['kind'] in ('place','spread','resolution') for a in fresh),'occupied')
    need(all(x<=check<y for x,y in map(ticks,right+bass)),'early chord')
    by_pc={a['m']%12:a for a in fresh}
    need(set(by_pc)=={s['degrees'][3],s['degrees'][5]},'destinations')
    time=keyaudit.clock(raw[1])
    scale=time(t+1)-time(t)
    assert time(z)-time(t)==scale*(z-t)
    return SimpleNamespace(s=SimpleNamespace(**s),t=t,z=z,check=check,time=time,scale=scale,
        moving={d:by_pc[s['degrees'][d]] for d in (3,5)},held=held[0],bass=bass[0],slot=i)


def propose(p,g,role,direction):
    import cadence9,poly10
    h=g.moving[role]
    m=h['m']
    a,b=ticks(h)
    need(b<=g.z and h['through']==h['event'],'outgoing tie')
    aux=poly10.scale(g.s,m,1).get(direction)
    need(aux is not None and abs(m-aux) in (1,2),'step')
    need(aux%12 not in cadence9.excluded(g.s) and aux%12 not in g.s.pcs,'alteration or unison')
    chord=[aux if x==m else x for x in g.s.voicing]
    need(chord==sorted(set(chord)) and chord[-1]-chord[0]<=12 and
         max(g.s.b+1,35)<=aux<=84,'register or crossing')
    def ms(v):
        return round(v*UNIT/g.scale)
    joint=max(ticks(n)[0] for n in g.moving.values())
    lift=max(g.check+1,g.t+round(.32*(g.z-g.t)),joint+ms(180))
    enter=lift+ms(14)
    release=enter+ms(108)
    last=release+ms(14)
    need(b-last>=ms(170),'no room for return')
    need(all(ticks(n)[1]>last for n in (g.bass,g.held,g.moving[8-role])),'support ended')
    # All changes live in a disposable scratch copy. Never export a modified player record.
    q=deepcopy(p)
    j=next(j for j,x in enumerate(p['actions']) if x is h)
    proposed=[(a,lift,m),(enter,release,aux),(last,b,m)]
    q['actions'][j:j+1]=[dict(h,on=x/PPQ,end=y/PPQ,m=k,kind='settled37') for x,y,k in proposed]
    q['actions'].sort(key=lambda n:n['on'])
    q['events']=[[n['m'],n['on'],n['end']-n['on'],n['bass']] for n in q['actions']]
    line=q['voicelines'][g.slot]
    for key in ('heard13','heard20','heard_beats','late_attack'):
        line.pop(key,None)
    voices=poly10.read([(n['m'],*ticks(n)) for n in q['actions'] if n['hand']=='R'],g.s.voicing,g.t,g.z)
    line.update(action='line',type='settled37',family='editorial neighbor',voices=voices,
                strikes=[[v for v in part if v[0]!=g.held['m']] for part in voices],
                keys=[m,aux,m],onsets=[a,enter,last],rank=g.s.voicing.index(m))
    return q,proposed


def pin(q,orig,proposed,decoded):
    import fingers15,substitution15
    rows=q['fingering']['assignments']
    host,=[r for r in rows if contact(r)==orig]
    need('transfer' not in host,'host transfer')
    rows.remove(host)
    part=[dict(host,tick=a,end=b,pitch=m) for a,b,m in proposed]
    rows.extend(part)
    rows.sort(key=contact)
    f=host['finger']
    sign=1 if proposed[1][2]>orig[2] else -1
    for alt in sorted(fingers15.FINGERS,key=lambda x:(abs(x-f-sign),x)):
        part[1]['finger']=alt
        if substitution15.verify(*decoded,rows):
            return f,alt
    raise Decline('no fixed fingering')


def preserved(p,q,g,orig,proposed,raw,data):
    import keyaudit
    need(g.slot not in q['round024']['omit'],'omitted')
    ns,tempo,ppq=keyaudit.decode(data)
    need((tempo,ppq)==raw[1:],'clock')
    old={(a,b,m,k) for a,b,m,k in raw[0]}
    need(orig in old and (proposed[0][0],proposed[-1][1],proposed[0][2],2)==orig
         and proposed[-1][2]==orig[2],'outer limits')
    need(proposed[0][1]>g.check and proposed[1][0]>g.check,'early change')
    need(all(any(k==m and track==2 and a<=g.check<b for a,b,k,track in ns)
             for m in g.s.voicing),'early chord')
    added={(*v,2) for v in proposed}
    need(len(ns)==len(old)+2 and set(ns)==(old-{orig})|added,'other contact')
    before={contact(a):a for a in p['fingering']['assignments']}
    after={contact(a):a for a in q['fingering']['assignments']}
    need(all(after.get(k)==r for k,r in before.items() if k!=orig),'assignment')
    need(all(after[(*v,2)]['finger']==before[orig]['finger'] for v in proposed[::2]),'principal finger')
    need(all(q[k]==p[k] for k in ('seed','registration','instrument','bass','structure','counterpoint')),'score')


def validate(p,q,g,orig,proposed,raw,data):
    import mr09,keyaudit
    from r024.strokes import strokes24
    from r024.physical.physical24 import analyze
    from r022.cadence import policy
    preserved(p,q,g,orig,proposed,raw,data)
    decoded=keyaudit.decode(data)
    strokes24._validate(q,data)
    need(mr09.verify(q,decoded)==p['mr09']['joined'],'MR09')
    src=p['round024']['details']['approaches']
    marks={r['event']:r['degree'] for r in src}
    new=policy.inspect(q,marks)
    need(len(new)==len(src) and not any(r['faults'] for r in new),'cadences')
    for r in new:
        if r['family']=='retained-seventh':
            fixed,=[v['start'] for v in r['lines'] if v['fixed']]
            need(any(x<r['join']<u and m==fixed and h==2 for x,u,m,h in decoded[0]),'literal tie')
    need(not analyze(q,decoded)['summary']['unresolved_exact'],'exact motion')


def negative(p,q,g,orig,proposed,raw,data):
    import assess10
    def reject(name):
        try:
            preserved(p,q,g,orig,proposed,raw,assess10.encode(q))
        except Decline as exc:
            assert str(exc)==name,(exc,name)
            return
        raise AssertionError(name)
    snapshot=list(q['round024']['omit'])
    q['round024']['omit']=[*snapshot,g.slot]
    reject('omitted')
    q['round024']['omit']=snapshot
    carry=next(a for a in q['actions'] if a==g.held)
    stop=carry['end']
    carry['end']=g.t/PPQ
    reject('early chord')
    carry['end']=stop
    row=next(r for r in q['fingering']['assignments'] if r['track']==0)
    old=row['finger']
    row['finger']=1+(old%5)
    reject('assignment')
    row['finger']=old
    head=next(a for a in q['actions'] if a['kind']=='settled37' and ticks(a)==proposed[0][:2])
    orig_end=head['end']
    head['end']=g.check/PPQ
    full=proposed[0]
    proposed[0]=(full[0],g.check,full[2])
    reject('early change')
    head['end']=orig_end
    proposed[0]=full
    assert assess10.encode(q)==data
    preserved(p,q,g,orig,proposed,raw,data)


def trial(p,raw,item,tests):
    import assess10, keyaudit
    i=item['slot']
    r=dict(panel=item['panel'],index=item['index'],slot=i,design=item['line'],degree=item['degree'],
           instrument=p['instrument'],school=p['round024']['school'],prior=bool(item['base']['active']),attempts=[])
    try:
        g=original(p,i,raw)
    except Decline as exc:
        r['decline']=str(exc)
        return r
    for role in (5,3):
        for sign in (-1,1):
            row=dict(role=role,sign=sign)
            r['attempts'].append(row)
            try:
                q,notes=propose(p,g,role,sign)
                orig=(*ticks(g.moving[role]),g.moving[role]['m'],2)
                midi=assess10.encode(q)
                decoded=keyaudit.decode(midi)
                need(keyaudit.scan(*decoded)['passed'],'key audit')
                fingers=pin(q,orig,notes,decoded)
                validate(p,q,g,orig,notes,raw,midi)
            except Decline as exc:
                row['refused']=str(exc)
                continue
            except (ValueError,AssertionError) as exc:
                row['refused']='native '+type(exc).__name__+' '+str(exc)[:115]
                continue
            negative(p,q,g,orig,notes,raw,midi)
            tests['accepted_with_negative_controls']+=1
            row.update(midi=digest(midi),notes=notes,fingers=fingers,
                departure_ms=round((g.time(notes[1][0])-g.time(g.t))/UNIT,3),
                third_ms=round((g.time(ticks(g.moving[3])[0])-g.time(g.t))/UNIT,3),
                length_ms=round((g.time(g.z)-g.time(g.t))/UNIT,3))
            r.setdefault('selected',len(r['attempts'])-1)
    return r


def summary(rows):
    ok=[r for r in rows if 'selected' in r]
    routes=[a for r in rows for a in r['attempts'] if 'midi' in a]
    return dict(slots=len(rows),requests=len({(r['panel'],r['index']) for r in rows}),
        feasible=len(ok),requests_with_any=len({(r['panel'],r['index']) for r in ok}),
        third=sum(any(a['role']==3 and 'midi' in a for a in r['attempts']) for r in ok),
        fifth=sum(any(a['role']==5 and 'midi' in a for a in r['attempts']) for r in ok),
        preferred=Counter(r['attempts'][r['selected']]['role'] for r in ok),
        routes=len(routes),declined=Counter(r['decline'] for r in rows if 'decline' in r),
        refusals=Counter(a['refused'] for r in rows for a in r['attempts'] if 'refused' in a))


def main():
    tasks=list(sources())
    os.chdir(PLAYER)
    sys.path.insert(0,str(PLAYER))
    import reader,keyaudit
    def fingerprint(x):
        # R036 replay uses json.dumps with its default whitespace.
        return digest(json.dumps(x,sort_keys=True,allow_nan=False,default=lambda v:v.item()).encode())
    assert Path(reader.__file__).parent==PLAYER
    runs,tests,rows=[],Counter(),[]
    for cfg,saved,slots in tasks:
        p=reader.chains(**cfg)
        data=reader.verified36(p)
        assert digest(data)==saved['reading']['midi']
        assert fingerprint(p['fingering']['assignments'])==saved['full']
        raw=keyaudit.decode(data)
        assert fingerprint(raw[1])==saved['clock']
        assert p['round024']['ground28']['earlier']
        assert {s['slot'] for s in slots}=={f['slot']+1 for f in p['round024']['ground28']['faults']}
        runs.append(dict(panel=saved['group'],index=saved['index'],midi=digest(data),hands=saved['full']))
        rows.extend(trial(p,raw,item,tests) for item in slots)
        assert reader.verified36(p)==data
        if len(runs)==1 or len(runs)%10==0:
            print(len(runs),summary(rows),flush=True)
    assert len(rows)==76 and len(runs)==45 and sum(r['prior'] for r in rows)==62
    report=dict(player=PLAYER.name,method=digest(Path(__file__).read_bytes()),
        plan=digest((HERE/'PLAN.md').read_bytes()),sources=fingerprint(runs),
        trials=fingerprint(rows),overall=summary(rows),controls=tests)
    for field in ('panel','degree','instrument','prior','school','design'):
        report[field]={str(k):summary([r for r in rows if r[field]==k]) for k in sorted({r[field] for r in rows})}
    chosen=[r['attempts'][r['selected']] for r in rows if 'selected' in r]
    if chosen:
        from statistics import median
        for key in ('departure_ms','third_ms','length_ms'):
            v=[r[key] for r in chosen]
            report[key]=[min(v),median(v),max(v)]
    LOCAL.mkdir(parents=True,exist_ok=True)
    (LOCAL/'trials.json').write_text(json.dumps(dict(sources=runs,rows=rows),indent=1)+'\n')
    (HERE/'results.json').write_text(json.dumps(report,indent=1)+'\n')
    print('complete',report['overall'])


if __name__=='__main__':
    main()
