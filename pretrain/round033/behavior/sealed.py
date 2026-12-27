"""Unmodified sealed R033. Generated, score-specific diagnostics, no imported repertoire."""
from hashlib import sha256
import json,os,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import stock

assert sys.argv[1:] in ([],['--before'])
TAG='before' if sys.argv[1:] else 'sealed'
if TAG=='before':
    SEAL=stock.ROOT/'local/round033/player-bfdbf60bbf7b'
    PINS={'zip':'f6f21fea19b454dbfc32e4c0c04e93ac5ee4fab2ac5fbc87356f30853970d931',
          'manifest':'c534d76160a8feb14e5d923e4824f0336000f714300a36b35946c22606007cca'}
else:
    SEAL=stock.ROOT/'local/round033/player-646faf48671a'
    PINS={'zip':'f9a231b02e526dd382467725d28baf17348c6da779c44b5ac29b37b1ce8966c4',
          'manifest':'8aed82ab2e4043b88128615fb43ebb0ce86788cdd57e061d66d89faa869211dd'}
STYLES={'3/4':('chaconne','passacaille'),'6/8':('sicilienne','gigue'),'12/8':('sicilienne','gigue')}
GRIDS={'3/4':'F3*3 | A2*2 D3 | E3:6 F3*2 | D3*2 G2',
       '6/8':'C3*3 | A2*1.5 D3*1.5 | F3*3 | D3*1.5 G2*1.5',
       '12/8':'F3*3 C3*3 | D3*1.5 G2*1.5 E3:6*3 | A2*6 | D3*3 G2*3'}
MODELS=('dance','dance8','pulse')
LABEL={'chaconne':'C','passacaille':'P','sicilienne':'S','gigue':'G'}
MODEL=dict(dance='full',dance8='i8',pulse='history')


def start():
    if not __debug__:
        raise ValueError('Keep assertions enabled')
    meta=SEAL/'r033/manifest.json'
    assert sha256(meta.read_bytes()).hexdigest()==PINS['manifest']
    assert sha256(SEAL.with_suffix('.zip').read_bytes()).hexdigest()==PINS['zip']
    doc=json.loads(meta.read_bytes())
    for k,h in doc['files'].items():
        assert sha256((SEAL/k).read_bytes()).hexdigest()==h,k
    stock.OUT.mkdir(exist_ok=True,parents=True)
    os.chdir(SEAL)
    sys.path.insert(0,str(SEAL))
    import reader
    assert Path(reader.__file__).parent==SEAL
    return doc['sha256']


def cases():
    for meter,t in GRIDS.items():
        f=6 if meter=='12/8' else 3
        cfg=dict(seed=33201,bpm=73,key='C',instrument='harpsichord',meter=meter,school='continuo')
        q=dict(cfg,text=t,finish=f'C3*{f}',passes=2)
        for school in stock.SCHOOLS:
            yield 'grid',dict(q,school=school)
        yield 'grid',dict(q,seed=33202,instrument='organ')
        yield 'off',dict(q,florid=0)
        yield 'light',dict(q,light=[0,2,4])
        yield 'fourth',dict(cfg,text=f'F3*{f} | C3*{f} | G2:4-3*{f} | C3*{f}')
        if meter=='3/4':
            for name,third in [('major','85n3'),('minor','853')]:
                yield name,dict(cfg,text=f'C3*3 | F3*2 Eb3 | Ab2:763*3 | G2:{third}*3',key='Cm')


def audit(name,cfg,p):
    import numpy as np
    import reader,keyaudit,substitution15
    from r029 import join29
    from r033 import pulse33,music33
    midi=reader.verified33(p)
    notes,tempo,ppq=keyaudit.decode(midi)
    assert ppq==960 and keyaudit.scan(notes,tempo,ppq)['passed']
    fingers=p['fingering']['assignments']
    assert substitution15.verify(notes,tempo,ppq,fingers)
    assert sorted((f['tick'],f['end'],f['pitch'],f['track']) for f in fingers)==notes
    summary=reader.performance(p)['summary']['physical']
    assert not summary['missing'] and not summary['unresolved_exact']
    assert p['mr06']['style']=='unspecified'
    trace=p['round024']
    assert trace['school']==cfg['school']
    meter=cfg['meter']
    width=960 if meter=='3/4' else 1440
    count=pulse33.PULSES[meter]
    slots=p['structure']
    left=[n for n in notes if n[-1]!=2]
    right=sorted((t,m,b) for t,b,m,h in notes if h==2)
    must=join29.sevenths(p,None)
    join29.complete(p,must,fingers)
    protected=set()
    if name in ('major','minor'):
        assert list(must)==[3] and must[3]['degree']==('V' if name=='major' else 'v')
        assert {m%12 for m in slots[3]['voicing']}=={0,5,7}
        assert {m%12 for m in slots[4]['voicing']}=={2,11 if name=='major' else 10,7}
        protected.update((3,4))
    if name=='fourth':
        i,=[j for j,s in enumerate(slots) if s['text']=='4']
        a,b=slots[i:i+2]
        start,join=round(ppq*a['t']),round(ppq*b['t'])
        assert b['text']=='3' and any(t<start and y==join and k%12==a['degrees'][4]
             and any(u==join and k-m in (1,2) and m%12==b['degrees'][3] for u,m,z in right)
             for t,k,y in right)
        protected.update((i-1,i,i+1))
    omit=set(trace['omit'])
    if name=='off':
        assert omit==set(range(len(slots)))
    elif name=='light':
        assert set(trace['allocation']['fixed'])=={i+j*((len(slots)-1)//2) for j in range(2) for i in cfg['light']}
        assert set(trace['allocation']['fixed'])<=omit
    def at(i):
        s=slots[i]
        a=round(ppq*s['t'])
        return [list(n) for n in right if a<=n[0]<a+round(ppq*s['d'])]
    log=trace.get('pulse33')
    if cfg.get('upper') is None:
        assert log is None
    else:
        assert (log['meter'],log['label'],log['model'])==(meter,LABEL[cfg['style']],MODEL[cfg['upper']])
    clock=keyaudit.clock(tempo)
    details=[]
    results=dict(opened=[],compact=[],triples=[],unconfirmed=[])
    for v in p['voicelines']:
        if 'pulse33' not in v:
            continue
        i=v['slot']
        s=slots[i]
        site=v['pulse33']
        a=round(ppq*s['t'])
        groups=[]
        for t,m,b in right:
            if a-width<=t<a and (not groups or clock(t)-clock(groups[-1])>60000*ppq):
                groups.append(t)
        last=min(3,len(groups)) if a>=width else -1
        pos=round(s['beat']*ppq/width)
        assert 0<=pos<count
        model=music33.weights()[pulse33.family(meter)][log['model']]
        ps,q=pulse33.predict(model,meter,pos,last,log['label'])
        draw=np.random.default_rng([cfg['seed'],i,33033]).random(2).tolist()
        phase=min(3,sum(draw[0]>=sum(ps[:j]) for j in (1,2,3)))
        past_same=site['previous']==last
        forecast=(ps==site['probabilities'] and q==site['conditional'] and draw==site['draw'] and
                  pos==site['position'] and phase==site['phase'] and (draw[1]<q[phase])==site['third'] and past_same)
        same=at(i)==site['proposed']
        confirmed=forecast and same
        if confirmed:
            results['opened' if phase else 'compact'].append(i)
            if site['triple']:
                results['triples'].append(i)
        else:
            results['unconfirmed'].append(i)
        assert sorted(n[1:] for n in site['before'])==sorted(n[1:] for n in site['proposed'])
        details.append(dict(i=i,phase=site['phase'],triple=site['triple'],long=site['long'],
              same=same,forecast=forecast,history=past_same,masked=i in omit,protected=i in protected,
              changed=site['before']!=site['proposed'],proposal=stock.digest(site['proposed']),
              previous=site['previous'],position=site['position'],probabilities=site['probabilities'],
              conditional=site['conditional'],draw=site['draw']))
    if log:
        assert all(log[k]==v for k,v in results.items())
    else:
        assert not details
    return dict(midi=sha256(midi).hexdigest(),clock=stock.digest(tempo),notes=stock.digest(notes),
                left=stock.digest(left),right=stock.digest(right),fingers=stock.digest(fingers),
                onsets=stock.digest([t for t,m,b in right]),pitch_release=stock.digest(sorted((m,b) for t,m,b in right)),
                masked=sorted(omit),protected=sorted(protected),details=details,verification=results,
                mask_contacts=stock.digest([at(i) for i in sorted(omit)]),
                guard_contacts=stock.digest([at(i) for i in sorted(protected)]))


def main():
    print(start(),flush=True)
    import reader
    with (stock.OUT/(TAG+'.jsonl')).open('w') as out:
        for j,(name,base) in enumerate(cases()):
            print(j,name,base['meter'],base['school'],flush=True)
            jobs=[dict(base,style=style,upper=mode) for mode in MODELS for style in STYLES[base['meter']]]
            if name=='off':
                jobs.append(dict(base,style='unspecified'))
            for cfg in jobs:
                try:
                    p=reader.chains(**cfg)
                    result=audit(name,cfg,p)
                except reader.NoReading as error:
                    result=dict(decline=[e.get('stage') for e in error.args[1]])
                except (ValueError,AssertionError) as error:
                    import traceback
                    result=dict(failure=traceback.format_exc()[-500:])
                    print('FAIL',cfg,result,flush=True)
                print(stock.serial(dict(j=j,name=name,cfg=cfg,**result)),file=out,flush=True)
                if any(d['masked'] or d['protected'] or not d['forecast'] for d in result.get('details',[])):
                    print('review',j,cfg,flush=True)


if __name__=='__main__':
    main()
