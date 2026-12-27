"""Keep the earlier listening repertoire, then add measured interventions at the same reader."""
from pathlib import Path
import json,sys
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'round024')]
import early
import takes
import check_reach
import check_arrival
from opening import panel

STEPS=dict(text='C3 D3 E3 F3 | E3 D3 C3 D3',key='C',meter='2/2',bpm=68,
    passes=3,finish='C3*4',instrument='harpsichord',school='continuo')


def extra(render,bank):
    import reader,keyaudit
    from unittest.mock import patch
    import play
    previous=json.loads((HERE.parent/'round024/takes.json').read_bytes())['cases']
    assert json.loads(json.dumps(bank))==previous and len(bank)==51
    probes=[]
    hits=[]
    for lag,seed,event in [(8,25133,11),(16,25152,21),(8,25123,18)]:
        name='return-'+(str(lag) if seed!=25123 else 'answer')
        inst=dict(event=event,lag=lag)
        pair=[]
        for arm,hide in [('hidden',True),('full',False)]:
            tag=name+'-'+arm
            cfg=dict(STEPS,seed=seed,repeat=dict(inst,hide=hide))
            p=render(tag,cfg)
            result=p['round024']['echo25']
            row=result['rows'][0]
            assert row['event']==event and row['source_event']==event-lag
            take=takes.reading(p)
            cut,stop=take['bass'][event:event+2]
            strikes=sorted([round((a-cut)*1000),m] for m,a,b,r in take['notes']
                if cut<=a<stop and m>p['bass'][event][0])
            bank[tag].update(start=cut,attacks=strikes,observed=row)
            pair.append([len(strikes),row['target']])
        proof=result['comparison']
        assert proof['passed'] and proof['changed_attacks'] and proof['all_grips']
        assert proof['source']==bank[name+'-hidden']['sha256']
        assert proof['candidate']==bank[name+'-full']['sha256']
        if seed==25133:
            assert pair==[[1,0],[7,1]]
        hits.append(dict(name=name,change=pair,comparison=proof))
        probes.append([name+'-hidden',name+'-full',event,0,stop-cut])
    for row in json.loads((HERE/'anticipate/frozen.json').read_bytes())['dev']:
        if row['name']!='Cm' or row['instrument']!='harpsichord':
            continue
        quality=row['degree']
        cfg=check_reach.config(['Cm',25636,quality,'harpsichord'],True)
        name='fast-'+('major' if quality=='V' else 'minor')
        for arm,request in [('strike',False),('hold',True)]:
            tag=name+'-'+arm
            p=render(tag,cfg if request else dict(cfg,anticipate=False))
            assert bank[tag]['sha256']==row['result' if request else 'source']
            assert check_arrival.confirm(p,quality)==([] if request else ['held seventh'])
            take=takes.reading(p)
            bank[tag].update(approach=take['bass'][6],arrival=take['bass'][7])
            if request:
                notes=keyaudit.decode(reader.verified25(p))[0]
                def sounding(t):
                    return sorted(m for a,u,m,h in notes if a<=t<u)
                assert sounding(8000)==[44,72,77,79]
                assert sounding(9800)==[43,71 if quality=='V' else 70,74,79]
                assert any(m==79 and a==7680 and u>9800 for a,u,m,h in notes)
        probes.append([name+'-strike',name+'-hold',6,0,2.1])
    case,seed=json.loads((HERE/'early.json').read_bytes())['selected'][0]
    players,meta=early.trio(case,seed)
    assert meta['candidate'] and all(meta['held'].values())
    labels=['dotted','even','three']
    for tag,src in zip(labels,early.SOURCES,strict=True):
        p=render('pulse-'+tag,early.panel.options(case,seed,src),players[src])
        offer=p['voicelines'][0]['bar25']['sweep']
        bank['pulse-'+tag].update(upper=src,attacks=offer['attacks'])
    for a,b in zip(labels,labels[1:]+labels[:1],strict=True):
        probes.append(['pulse-'+a,'pulse-'+b,0,0,1.35])
    cfg=panel.config('short',71104)
    base=render('opening-original',cfg)
    original=play.perform
    clock=tuple(v['mpb'] for v in base['trajectory'])
    def fixed(*args,**kw):
        return original(*args,**dict(kw,clock33=clock))
    with patch.object(play,'perform',fixed):
        p=render('opening-up',dict(cfg,opening=dict(mode='long')))
        assert p['round024']['opening25']['changed']==1
        fixed_pair=panel.match(base,p,0)
        assert all(fixed_pair[k] for k in ('clock','left','tempo','grips'))
        assert not fixed_pair['taps']
    probes.append(['opening-original','opening-up',0,0,.4])
    return dict(probes=probes,history=hits,opening=fixed_pair)


if __name__=='__main__':
    takes.main(Path(sys.argv[1]).resolve(),report=HERE,extra=extra)
