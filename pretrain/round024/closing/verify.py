"""Check training-serving parity and sensitivity to MR05's 0.16 to 2.5 s/q screen."""
from collections import Counter, defaultdict
from math import isclose, log
from statistics import median
import json
import sys

import closing24 as clock
import fit
import align
from supplement import incumbent


def main():
    audit=json.loads(fit.CELLS.with_name('audit.json').read_text())
    assert audit['cells_sha256']==fit.digest(fit.CELLS)
    for path in ('local/work/aligned.json','pretrain/microrhythm/placement_performance.py',
                 'pretrain/microrhythm/pair_scan.py'):
        assert audit['sha256'][path]==fit.digest(fit.ROOT/path)
    assert audit['sha256']['player/align.py']==fit.digest(fit.PLAYER/'align.py')
    sys.path.insert(0,str(fit.ROOT/'pretrain/microrhythm'))
    import pair_scan as source
    import placement_performance as mr05
    model=clock.model()
    scored,_=fit.load((1,2,3,4,5))
    index={(r['work'],r['player'],r['take'],r['site']):r for r in scored}
    signatures,_=mr05.signatures()
    bars=source.bar_map(fit.ACORD)
    scores={w:fit.corpus.prepare(s,fit.corpus.SIG[w]) for w,s in fit.corpus.scores(fit.ACORD).items()}
    written={}
    for w,seq in scores.items():
        written[w]=plan=[]
        for event in seq:
            bar,beat,_=source.metric(bars[w],event['on'])
            n,d=signatures[w,bar]
            plan.append(dict(n=n,d=d,start=event['on'],length=event['d'],cycle=0,beat=beat))
    midi=align.readzip(fit.ACORD)[1]
    takes=json.loads((fit.LOCAL/'work/aligned.json').read_text())
    tally=Counter()
    extra=defaultdict(list)
    for take in takes:
        work,p,t=key=take['piece'],take['player'],take['take']
        seq=scores[work]
        plan=written[work]
        _,times=source.verified(seq,take['groups'],midi[key])
        accepted=dict(source.spans(seq,times))
        prefix=[]
        uncensored=[]
        for i,event in enumerate(seq[:-1]):
            prediction=clock.predict(plan,i,prefix)
            all_positive=clock.predict(plan,i,uncensored)
            r=index.pop((*key,i),None)
            if r is not None:
                if prediction['phase']=='rest':
                    tally['rest_abstained']+=1
                    assert r['phase']=='body' and r['pause']==1
                else:
                    assert prediction['phase']==r['phase']
                    assert isclose(log(prediction['forecast']/r['ref']),fit.forecast(model,r)['ending'],abs_tol=1.e-12)
                    tally['matched']+=1
            # Only now reveal the measured period. The score-derived clock never sees 'times'.
            period=None
            if (times[i] is not None and times[i+1] is not None and times[i+1]>times[i]
                and event['on']+event['d']==seq[i+1]['on']):
                period=(times[i+1]-times[i])/event['d']
            prefix.append(period if i in accepted else None)
            q=all_positive
            if work>=4 and period and q['forecast'] and q['phase'] in fit.PHASE.values():
                z=log(q['base']/period)
                e=log(q['forecast']/period)
                ref=median(uncensored[-q['prefix']:])
                candidate=z+log(incumbent(*seq[-2:],ref)) if q['phase']=='approach' else z
                extra[work,q['phase']].append(dict(work=work,player=p,new=r is None,
                    meter=abs(z),corrected=abs(e),installed=abs(candidate)))
            uncensored.append(period)
    assert not index and sum(tally.values())==len(scored)
    held=defaultdict(dict)
    for (work,phase),rows in extra.items():
        weights=fit.mass(rows)
        held[work][phase]=dict(n=len(rows),additional=sum(r['new'] for r in rows),
            mae={k:round(float(weights@[r[k] for r in rows]),7) for k in ('meter','corrected','installed')})
    out=dict(agreement=tally,all_positive=held,alignment=audit['sha256']['local/work/aligned.json'])
    fit.save(fit.HERE/'parity.json',out)


if __name__=='__main__':
    main()
