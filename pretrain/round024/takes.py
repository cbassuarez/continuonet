"""Exact single-model readings for the existing take codec."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE))
from audit import repertoire

CHANGE='C3*4 | F3*4 | G3*4 | C3*4 | D3*4 | F2*4 | G2*4 | C3*4'
STUDIES={
    8:('C3*2 A2*2 | F2*2 D3*2 | G2*2 E3*2 | A2*2 F3*2','C','C3*4',1,240805,17,72),
    16:('G2*2 A2*2 | Bb2*2 G2*2 | C3*2 D3:#*2 | G2*2 F2*2','Gm','G2*4',.5,240854,19,79)
}


def reading(p):
    import record,acoustics11
    sec=record.clock(p)[1]
    return dict(bass=[sec(t) for m,t,*_ in p['bass']],length=sec(p['length']),
                notes=[[n['m'],sec(n['on']),sec(n['end']),int(rank)]
                       for n,rank in zip(p['actions'],acoustics11.registered(p),strict=True)])


def compare(pair,event,lag,pitch):
    import reader,keyaudit,record
    original,hidden=pair
    def decision(p):
        return next(r['recall24'] for r in p['voicelines'] if 'recall24' in r)
    a,b=map(decision,pair)
    assert a['note']==b['note']==pitch and a['event']==b['event']==event
    assert a['x']==b['x'] and a['draw']==b['draw'] and a['past']==b['past']
    assert a['visible']==a['past'] and b['visible']==[s for s in a['past'] if s[0]!=event-lag]
    assert len(a['visible'])==len(b['visible'])+1 and a['hold']!=b['hold']
    assert not any('refused' in r for r in (a,b))
    cut=min(a['release'],b['release'])
    for k in ('structure','expanded','registration','seed','key','bass'):
        assert original[k]==hidden[k],k
    def prior(p):
        data=reader.performance(p)
        return sorted((x['tick'],min(cut,x['end']),n['pitch'],n['track'],x['finger'])
                for n in data['contacts'] for x in n['physical']['segments'] if x['tick']<cut)
    fingers=prior(original)
    assert fingers==prior(hidden)
    def contacts(p):
        notes,t,ppq=keyaudit.decode(reader.verified24(p))
        return ([(a,min(u,cut),m,h) for a,u,m,h in notes if a<cut],
                [r for r in t if r[0]<cut], [(a,u,m,h) for a,u,m,h in notes if h!=2])
    x,y=map(contacts,pair)
    assert x[:2]==y[:2]
    def changes(p):
        return [[round(n['on']*960),round(n['end']*960),n['hand']] for n in p['actions']
                if n['m']==pitch and round(n['end']*960)>=cut and round(n['on']*960)<a['edge']+1920]
    old,new=map(changes,pair)
    assert old!=new
    return dict(lag=lag,cue=event-lag,event=event,note=pitch,draw=a['draw'],
                probability=[r['probability'] for r in (a,b)],hold=[a['hold'],b['hold']],
                first_tick=cut,seconds=record.clock(original)[1](cut/960),
                prefix_contacts=len(x[0]),prefix_segments=len(fingers),fingers_equal=True,
                contacts=[old,new],same_complete_left=x[2]==y[2])


def main(player, *, report=HERE, extra=None):
    os.chdir(player)
    sys.path.insert(0,str(player))
    import reader
    meta=json.loads((player/('r'+report.name[-3:])/'manifest.json').read_bytes())
    path=ROOT/'local'/report.name/('takes-'+player.name)
    path.mkdir(exist_ok=True)
    output={}
    results={}
    bank={}
    def render(name,options,p=None):
        if p is None:
            p=reader.chains(**options)
        midi=reader.verified24(p)
        data=reader.performance(p)
        assert data['midi']==sha256(midi).hexdigest()
        take=dict(reading(p),rounds=options.get('passes',1))
        output[name]=dict(config=options,take=take)
        bank[name]=dict(sha256=data['midi'],events=len(take['bass']),contacts=len(take['notes']),
                        seconds=take['length'],seed=p['seed'])
        (path/(name+'.mid')).write_bytes(midi)
        return p
    for lag,(text,key,finish,florid,seed,event,pitch) in STUDIES.items():
        base=dict(text=text,key=key,finish=finish,florid=florid,seed=seed,timing='micro',
                  meter=4,passes=3,bpm=84)
        pair=[render(f'memory-{lag}-{arm}',dict(base,remember=dict(lag=lag,event=event,hide=hide)))
              for arm,hide in [('full',False),('hidden',True)]]
        results[str(lag)]=compare(pair,event,lag,pitch)
        print(results[str(lag)])
    for instrument in ('harpsichord','organ'):
        hashes=set()
        for mode in ('near','shift','thin','breath'):
            name=instrument+'-'+mode
            p=render(name,dict(text=CHANGE,key='C',seed=24034,instrument=instrument,
                meter=4,passes=1,bpm=80,timing='micro',florid=0,study=dict(mode=mode,event=4)))
            result=p['round024']['details']
            assert result['selected']==mode
            if mode!='near':
                g=result['attempts'][mode]['guard']
                assert g['passed'] and g['same_fingers']
            obs=reader.performance(p)['joins'][3]['R']
            bank[name].update(grip=obs['after'],gap=obs['gap_ms'])
            hashes.add(bank[name]['sha256'])
        assert len(hashes)==4
    for name,cfg in repertoire():
        if name=='clause':
            continue
        render(name,cfg)
    for mode in ('up','down','rasgueado'):
        p=render('roll-'+mode,dict(text='C3*4 | F3*4 | G3*4 | C3*4',seed=71104,key='C',bpm=78,
                                   meter=4,study=dict(mode=mode)))
        assert p['round024']['changed']
    from check_turn import CASES,compare as compare_turn
    key,meter,bpm,text=CASES['short']
    cfg=dict(text=text,key=key,meter=meter,bpm=bpm,seed=813)
    source=render('bass-plain',cfg)
    turn=render('bass-pince',dict(cfg,pince={}))
    example=compare_turn(source,turn)
    assert example['event']==2
    bank['bass-pince'].update(example)
    for seed,event,modes in [
          (24934,5,('held_up','held_down')),
          (24816,6,('crush','passing','alternate','redistribute'))]:
        cfg=dict(text='C3*4 | A2*4 | F3*4 | D3*4 | G3*4 | E3*4 | F3*4 | G3*4 | C3*4',
                 meter=4,key='C',seed=seed,bpm=78,school='continuo',instrument='harpsichord',
                 timing='auto',closing='key',study=dict(mode='reference'))
        plain='held-plain' if event==5 else 'sweep-plain'
        render(plain,cfg)
        for mode in modes:
            name=mode.replace('_','-')
            p=render(name,dict(cfg,stroke=dict(mode=mode,event=event)))
            log=p['strokes24']
            assert log['reference']==bank[plain]['sha256'] and log['applied']==1
            bank[name].update(event=event,source=plain)
    from style import editorial24
    for pulse,p in editorial24.triplet(reader).items():
        name='pulse-'+str(pulse)
        render(name,editorial24.options(pulse),p)
        bank[name].update(editorial=True,beat=pulse)
    for style in ('chaconne','passacaille','sicilienne'):
        cfg=dict(editorial24.options(seed=241405),style=style)
        render('dance-'+style,cfg)
    for mode in ('major','minor'):
        cfg=dict(output['seventh-'+mode]['config'],study=dict(mode='reference'))
        render('reference-'+mode,cfg)
    from check_arrival import config,confirm
    for seed,amount,tag in [(24378,1,'clause'),(24515,0,'gap')]:
        for quality,kind in (('V','major'),('v','minor')):
            cfg=config('Cm',quality,seed,amount)
            for planned in (False,True):
                name=tag+'-'+kind+('-move' if planned else '-stay')
                p=render(name,dict(cfg,clauses=[4,6] if planned else []))
                assert not confirm(p,quality)
                if planned:
                    row=p['round024']['phrasing'][0]
                    assert row['selected']=='shift'
                    bank[name].update(joint=row['joint'],probabilities=row['conditional'])
    import legacy06
    render('study312',legacy06.preset('312'))
    additions=extra(render,bank) if extra else {}
    checkpoint=meta['sha256']
    (path/'source.json').write_text(json.dumps(dict(checkpoint=checkpoint,takes=output))+'\n')
    (report/'takes.json').write_text(json.dumps(dict(checkpoint=checkpoint,cases=bank,comparisons=results,**additions),indent=2)+'\n')
    print(path)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('player',type=Path)
    main(parser.parse_args().player.resolve())
