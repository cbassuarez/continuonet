"""R030 left-turn probe. Retain aggregate diagnostics, no saved player output."""
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import json,os,sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
SEAL=ROOT/'local/round030/player-aaf652a923e2'
PINS={'manifest':'885cb24104d494431ae4cbf39f8e676dc667b1ff0094b36dcce380a974a6a58e',
      'zip':'88711d30e072f45de4ebb057dc7f3d199b6528ba010cf86442014eb683911e06'}
SEEDS=(813,71102,31081)
PRACTICES=('continuo','couperin','diruta','santamaria')
TESTS={
 'V763': ('Cm',4,76,'C3*2 F2:6*2 | Ab2:763*2 G2:85n3*2',[2]),
 'v763': ('Cm',4,76,'C3*2 F2:6*2 | Ab2:763*2 G2:853*2',[2]),
 'sixth': ('Bm',3,68,'E3:53*2 F#3:#3*2 G3:6*2 | F#3:#3*3',[2]),
 'V6': ('Cm',4,72,'C3 Eb3:6 D3 F3 | Eb3:6 D3 Ab3:6 G3:n',[6]),
 'v6': ('Cm',4,72,'C3 Eb3:6 D3 F3 | Eb3:6 D3 Ab3:6 G3:853',[6]),
 'short': ('C',4,70,'C3:53*2 E3:6 D3:53 | G2:53*2 C3:53*2',[3]),
 'internal': ('C',4,72,'C3 F3 D3 G3 | C3 E3:6 D3 G3 | C3 D3 G2 C3',[3,7]),
 'repeated': ('C',4,72,'G2 C3 E3:6 D3 | G2 C3 F3 D3 | G2*2 C3*2',[8]),
}


def start():
    path=SEAL/'r030/manifest.json'
    assert sha256(path.read_bytes()).hexdigest()==PINS['manifest']
    assert sha256(SEAL.with_suffix('.zip').read_bytes()).hexdigest()==PINS['zip']
    for name,pin in json.loads(path.read_bytes())['files'].items():
        assert sha256((SEAL/name).read_bytes()).hexdigest()==pin,name
    os.chdir(SEAL)
    sys.path.insert(0,str(SEAL))


def config(name,seed=813,practice='continuo',**kw):
    k,m,b,t,indices=TESTS[name]
    return dict(dict(text=t,key=k,meter=m,bpm=b,school=practice,seed=seed,instrument='harpsichord'),**kw)


def locations(p,name):
    slots=p['structure']
    windows=TESTS[name][-1]
    tagged={slots[r['approach']]['event']:r['kind'] for r in p['cadential']['cadences']}
    assert all(t in tagged for t in windows)
    custom={r['event']-1:r['degree'] for r in p['round024']['details'].get('approaches',[])}
    if name in ('V763','v763','V6','v6','sixth'):
        assert custom[windows[0]]==('v' if name[0]=='v' else 'V')
    close={t+k for t in tagged for k in (0,1)}
    def role(i):
        if i in windows:
            return 'approach'
        if i-1 in windows:
            return 'arrival'
        if i in close:
            return 'other_close'
        if i+1 in windows:
            return 'before'
        if i-2 in windows:
            return 'after'
        return 'other'
    return role,tagged[windows[0]],close


def verify(p,q,cfg):
    import reader,keyaudit,substitution15
    from r029 import join29
    from r024.strokes.strokes24 import _validate
    old=reader.verified24(p)
    log=q['round024']['pince']
    assert log['reference']==sha256(old).hexdigest()
    assert log['status']=='explicit'
    event=log['event']
    selected,=[r for r in log['decisions'] if r['event']==event]
    first,aux,back=selected['notes']
    live=reader.chains(**cfg,pince=dict(event=event))
    data=reader.verified24(q)
    assert reader.verified24(live)==data and live['fingering']==q['fingering']
    for key in ('structure','trajectory','registration','bass','key','counterpoint','cadential','voicelines'):
        assert p[key]==q[key]==live[key]
    _validate(q,data)
    notes,tempo,ppq=keyaudit.decode(data)
    base,prev,k=keyaudit.decode(old)
    assert tempo==prev and ppq==k==960
    assert keyaudit.scan(notes,tempo,ppq)['passed']
    assert substitution15.verify(notes,tempo,ppq,q['fingering']['assignments'])
    prior=Counter(base)
    principal=first[0],back[1],first[2],0
    assert prior[principal]==1
    prior[principal]-=1
    prior.update([(*first,0),(*aux,1),(*back,1)])
    assert prior==Counter(notes)
    def fingers(piece):
        return {(r['tick'],r['track'],r['pitch']):(r['finger'],r.get('transfer'))
                for r in piece['fingering']['assignments']}
    orig,new=fingers(p),fingers(q)
    assert len(orig)+2==len(new) and all(new[a]==v for a,v in orig.items())
    f0,f1,f2=log['fingers']
    assert f0==f2!=f1 and [new[t,h,m][0] for (t,u,m),h in zip((first,aux,back),(0,1,1))]==log['fingers']
    assert back[2]==first[2] and 0<back[2]-aux[2]<=2
    hand=reader.performance(live)['summary']['physical']
    assert not hand['missing'] and not hand['unresolved_exact']
    def judged(piece):
        try:
            out=join29.judge(piece,dict(after=None,keep=None),None,projection=None)
            assert not out['pause_ms'] and not out['edits']
            return 'passed'
        except ValueError as e:
            return str(e)
    reference,played=judged(p),judged(q)
    assert reference==played
    time=keyaudit.clock(tempo)
    ms=lambda x,y:(time(y)-time(x))/(1000*ppq)
    start,finish,m=principal[:3]
    later=round(960*p['bass'][event+1][1])
    right=[(a,b,n) for a,b,n,h in notes if h==2 and b>start and a<finish]
    active=[n-m for a,b,n in right if ms(back[0],a)<64]
    assert not active or min(active)>=9
    assert not any(ms(start,a)>=59 and ms(back[0],a)<64 for a,b,n in right)
    assert not any((n-aux[2])%12 in (1,11) for a,b,n in right if b>aux[0] and a<aux[1])
    assert not any((a,b,n,h) not in [(*first,0),(*aux,1),(*back,1)]
            for a,b,n,h in notes if h!=2 and b>start and a<finish)
    sustain=ms(back[0],finish)
    assert sustain>=309 and sustain/ms(start,finish)>=.549
    return dict(event=event,judge=played,source=log['reference'],sha=sha256(data).hexdigest(),
            p_mordent=selected['prob']['mordent'],p_any=1-selected['prob']['plain'],
            upper_clearance=min(active,default=None),upper_attacks=sum(start<=a and ms(back[0],a)<64 for a,b,n in right),
            advance=ms(start,back[0]),sustain=sustain,retained=sustain/ms(start,finish),
            release1=ms(first[1],aux[0]),release2=ms(aux[1],back[0]),
            to_next=ms(back[0],later),after_gap=ms(finish,later),
            finger_margin=hand['L']['min_margin_ms'])


def assay(name,cfg):
    import reader
    from r024.bank import turn24
    try:
        p=reader.chains(**cfg)
    except reader.NoReading as ex:
        return dict(status='no source',reason=str(ex)[:80])
    role,kind,closed=locations(p,name)
    full=turn24.apply(p)
    log=full['round024']['pince']
    base=reader.verified24(p)
    if log['status']=='declined':
        assert reader.verified24(full)==base
    left=[a for a in p['actions'] if not a['bass'] and a['hand']=='L']
    sites=[]
    for row in log['decisions']:
        i=row['event']
        status=row['reason']
        if 'notes' in row:
            selected=turn24.apply(p,event=i)
            detail=selected['round024']['pince']
            if detail['status']=='explicit':
                assert i not in closed and i==detail['event']
                status='verified'
                details=verify(p,selected,cfg)
            else:
                status=detail['decisions'][0]['reason']
                assert reader.verified24(selected)==base
                details=None
        else:
            details=None
        sites.append(dict(event=i,role=role(i),status=status,offered='notes' in row,details=details))
    choices=[s['details'] for s in sites if s['details']]
    assert bool(choices)==(log['status']=='explicit')
    if choices:
        default=max(choices,key=lambda r:r['p_mordent'])
        assert log['event']==default['event'] and sha256(reader.verified24(full)).hexdigest()==default['sha']
    return dict(status='ok',kind=kind,sites=sites,ordinary=Counter(a['kind'] for a in left),
          marked=Counter(a['kind'] for a in left if role(a['event']) in ('arrival','approach')))


def summary(items):
    complete=[r for r in items if r['status']=='ok']
    sites=[s for r in complete for s in r['sites']]
    options=[s['details'] for s in sites if s['details']]
    def counts(field):
        return sum((Counter(r[field]) for r in complete),Counter())
    sizes=[sum(bool(s['details']) for s in r['sites']) for r in complete]
    roles=defaultdict(Counter)
    for s in sites:
        roles[s['role']][s['status']]+=1
    bounds={}
    for key in ('p_mordent','p_any','sustain','retained','advance','release1','release2',
                'upper_clearance','upper_attacks','to_next','after_gap','finger_margin'):
        values=[v[key] for v in options if v[key] is not None]
        if values:
            bounds[key]=[min(values),max(values)]
    return dict(planned=len(items),played=len(complete),cadences=Counter(r['kind'] for r in complete),
        sites=len(sites),screened=sum(s['offered'] for s in sites),verified=len(options),
        accepted=sum(bool(x) for x in sizes),choices=Counter(sizes),roles=roles,
        judge=Counter(v['judge'] for v in options),ordinary=counts('ordinary'),marked=counts('marked'),
        bounds=bounds)


def controls():
    import reader
    out={}
    for key,args in [('organ',dict(instrument='organ')),('quick',dict(bpm=160)),
                     ('light',dict(light=[2])),('off',dict(florid=0)),
                     ('low',dict(text='C2:53*2 E2:6 D2:53 | G2:53*2 C2:53*2'))]:
        cfg=config('short',**args)
        p=reader.chains(**cfg)
        q=reader.chains(**cfg,pince=dict(event=2))
        log=q['round024']['pince']
        assert log['status']=='declined' and reader.verified24(q)==reader.verified24(p)
        out[key]=log['decisions'][0]['reason']
    return out


def cuts():
    import reader
    out=[]
    for keep in (2,3,None):
        cfg=config('short',continuation=dict(keep=keep))
        p=reader.chains(**cfg)
        q=reader.chains(**cfg,pince=dict(event=2))
        z=reader.chains(**cfg,pince={})
        assert reader.verified24(q)==reader.verified24(z)!=reader.verified24(p)
        assert q['round024']['pince']['status']=='explicit'
        tokens=[r['round024']['join29']['after'] for r in (p,q)]
        same=tokens[0]==tokens[1]
        assert same==(keep==2)
        out.append(dict(keep=keep,event=2,unchanged=same,full=[r['round024']['sha256'] for r in (p,q)],
              contacts=[len(t['body']['physical']['rows']) for t in tokens],digests=[t['digest'] for t in tokens]))
    return out


def main():
    start()
    rows=[]
    for name in TESTS:
        for school in PRACTICES:
            for seed in SEEDS:
                cfg=config(name,seed,school)
                rows.append(dict(name=name,seed=seed,school=school,**assay(name,cfg)))
        print(name,summary(rows[-12:])['verified'],flush=True)
    result=dict(pins=PINS,controls=controls(),cuts=cuts(),all=summary(rows),
       by_name={n:summary([r for r in rows if r['name']==n]) for n in TESTS},
       by_school={n:summary([r for r in rows if r['school']==n]) for n in PRACTICES})
    result['sites']=[dict(name=r['name'],seed=r['seed'],school=r['school'],event=s['event'],role=s['role'],
                         sha=s['details']['sha']) for r in rows for s in r.get('sites',[]) if s['details']]
    print(result['all'])
    (HERE/'probe.json').write_text(json.dumps(result,indent=1,allow_nan=False,default=lambda v:v.item())+'\n')


if __name__=='__main__':
    main()
