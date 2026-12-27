"""Reconcile emitted-voice decisions with independent requests, control hands and clock."""
from collections import Counter,defaultdict
from pathlib import Path
from hashlib import sha256
import json,statistics,sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from exercises import digest,ROOT

lock=json.loads((HERE/'frozen.json').read_bytes())
out=ROOT/'local/round028'
arms=('ordinary','marked','reserved')


def compare(name):
    cases=lock[name]
    models={}
    rows={}
    hashes={}
    for arm in arms:
        data=(out/(name+'-'+arm+'.json')).read_bytes()
        payload=json.loads(data)
        assert payload['requests']==digest(cases)
        models[arm]=payload['model']
        hashes[arm]=digest([{k:v for k,v in r.items() if k!='seconds'} for r in payload['rows']])
        rows[arm]=payload['rows']
    if name=='pilot':
        # A fresh listening build needs only this small fixture and the sealed player.
        fields=('midi','fixed','left','guides','details','declined')
        keep={arm:[{k:v for k,v in r.items() if k in fields} for r in rows[arm]]
              for arm in ('ordinary','reserved')}
        (HERE/'pilot.json').write_text(json.dumps(keep,separators=(',',':'))+'\n')
    groups=defaultdict(Counter)
    refusal=Counter()
    controls=Counter()
    details=[]
    periods={arm:[] for arm in arms}
    for i,(cfg,a,b,c) in enumerate(zip(cases,*(rows[m] for m in arms),strict=True)):
        d=cfg['degree']
        inst=cfg['cfg']['instrument']
        output=dict(i=i)
        selected=c.get('details',{}).get('ground28',{})
        won=selected.get('selected')
        if 'declined' not in a:
            assert 'declined' not in c
            for key in ('fixed','left'):
                assert a[key]==c[key],(key,i)
            if won:
                assert a['midi']==selected['source'] and c['midi']!=a['midi']
                count=0
                for x,y in zip(a['guides'],c['guides'],strict=True):
                    assert not y['issues'],(i,y['issues'])
                    if y['start']<=selected['start']:
                        assert all(x[k]==y[k] for k in ('earlier','prior_keys','earlier_grips')),i
                        count+=1
                assert count
                controls['committed']+=selected['pinned']
                controls['selected']+=1
                controls['positions_withdrawn']+=len(selected['suppressed'])
                controls['readings_withdrawn']+=int(bool(selected['suppressed']))
                if a['finish']:
                    controls['with_finish']+=1
                    controls['different_finish']+=int(a['finish']!=c['finish'])
                for col,r in [('old',a),('new',c)]:
                    controls[col+'_late']+=sum(len(g['late']) for g in r['guides'])
                    controls[col+'_moving']+=sum(bool(g['late']) for g in r['guides'])
                controls['positions']+=len(c['guides'])
            else:
                assert a['midi']==c['midi'],i
                if selected['faults']:
                    refusal[selected['refusals'][-1]['reason']]+=1
        elif 'declined' not in c:
            assert 'recovered28' in c['details'] and not any(g['issues'] for g in c['guides'])
            controls['recovered']+=1
        else:
            assert a['declined']==c['declined']
        for arm,r in zip(arms,(a,b,c)):
            guides=r.get('guides',[])
            total=cfg['cfg']['passes']
            good=sum(not g['issues'] for g in guides)
            output[arm]=dict(midi=r.get('midi'),good=good,issues=[g['issues'] for g in guides])
            if 'declined' in r:
                output[arm]['declined']=r['declined']
            else:
                periods[arm].append(r['seconds'])
            for key in ('all',cfg['design'],inst,d,inst+'-'+d,cfg['cfg']['school']):
                groups[key][arm+'_readings']+=int(good==total)
                groups[key][arm+'_arrivals']+=good
                groups[key][arm+'_played']+=int(bool(guides))
                if arm=='reserved':
                    groups[key]['requested']+=1
                    groups[key]['endpoints']+=total
                    groups[key]['complete_regressions']+=int(good<output['ordinary']['good'])
            for j in range(total):
                kind=('end' if not cfg['cfg'].get('finish') else 'before_finish') if j==total-1 else 'return'
                if arm=='reserved':
                    groups[kind]['positions']+=1
                groups[kind][arm+'_arrivals']+=int(j<len(guides) and not guides[j]['issues'])
        details.append(output)
    assert groups['all']['complete_regressions']==0
    for inst in ('organ','harpsichord'):
        for d in ('V','v'):
            s=groups[inst+'-'+d]
            assert s['reserved_readings']>s['ordinary_readings']
    times={k:dict(median=statistics.median(v),maximum=max(v)) for k,v in periods.items()}
    print(name,groups['all'],controls,refusal)
    return dict(models=models,hashes=hashes,groups=groups,controls=controls,refusals=refusal,
                diagnostic_seconds=times,details=details)


if __name__=='__main__':
    summary={k:compare(k) for k in ('pilot','test')}
    summary['frozen']=sha256((HERE/'frozen.json').read_bytes()).hexdigest()
    (HERE/'results.json').write_text(json.dumps(summary,indent=1)+'\n')
