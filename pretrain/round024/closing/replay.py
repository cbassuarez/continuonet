"""Inspect the already emitted R024 clock without changing any model decisions."""
from collections import Counter
from hashlib import sha256
import json
from math import isclose, log
import os
from statistics import mean
import sys

import closing24 as clock
from fit import HERE,PLAYER,save,digest

sys.path.insert(0,str(HERE.parent/'voices'))
import verify_voices


def cases():
    for _,name,cfg,_ in verify_voices.cases():
        if name in ('major','minor','repeat','short312','suspensions','312','51c'):
            yield name,cfg
    for signature in ('3/4','6/8'):
        yield 'pair_'+signature,dict(text='A2*1.5 C3*1.5 | D3*1.5 F3:6*1.5 | E3:54-5#3*3 | A2*3',
            key='Am',meter=signature,bpm=78,seed=71102,passes=2,timing='micro',closing='key')


def inspect(p):
    import keyaudit,reader
    raw=reader.verified24(p)
    ledger=reader.performance(p)
    original=sha256(raw).hexdigest()
    assert original==ledger['midi']
    notes,tempo,ppq=keyaudit.decode(raw)
    assert tempo==ledger['tempo'] and ppq==ledger['ppq']
    elapsed=keyaudit.clock(tempo)
    rows=ledger['events']
    # Make retrospective fields unavailable, including every issued note and its timing.
    stripped={k:p[k] for k in ('meter','time_signature','bass','structure') if k in p}
    stripped['structure']=[{k:s[k] for k in ('part','beat','cycle','event')} for s in p['structure']]
    plan=clock.score(stripped)
    assert plan==clock.score(p)
    periods=[]
    phases=Counter()
    comparisons=[]
    final=[]
    placed=[r for r in p['cadence_pairs'] if r['level']=='terminal']
    for i,(a,e) in enumerate(zip(plan,rows,strict=True)):
        meter=e['meter']
        assert meter['signature_source']==a['source']
        assert meter['meter']==f"{a['n']}/{a['d']}" and meter['cycle']==a['cycle']
        width,accent,pulse=clock.pulse(a['n'],a['d'],a['beat'])
        assert (width,accent,pulse)==(meter['pulse_q'],meter['accent'],meter['fraction']==0.)
        q=clock.predict(plan,i,periods)
        phase=q['phase']
        phases[phase]+=1
        assert q['preparation_factor']==1.
        if phase in ('arrival','repeat','rest') or q['prefix']<clock.MIN_HISTORY:
            assert q['forecast'] is None
        else:
            assert q['band'][0]<q['forecast']<q['band'][1]
            if phase=='body':
                assert q['base']==q['forecast']
        if i+1==len(rows):
            assert phase=='arrival'
            break
        # Only after sealing the prediction do we inspect the next interval.
        t,u=e['tick'],rows[i+1]['tick']
        observed=(elapsed(u)-elapsed(t))/((u-t)*1.e6)
        assert observed>0
        periods.append(observed if isclose((u-t)/ppq,a['length']) else None)
        if q['forecast'] is not None:
            comparisons.append(abs(log(q['forecast']/observed)))
        if phase in ('preparation','approach'):
            scales=[r.get('approach_scale') for r in placed if r['approach_event']==i]
            final.append(dict(event=i,phase=phase,prefix=q['prefix'],estimate=q['forecast'],
                              emitted=observed,terminal_scale=scales))
    assert reader.verified24(p)==raw
    assert phases['arrival']==1
    return dict(midi=original,source=plan[0]['source'],meter=meter['meter'],phases=phases,
                compared=len(comparisons),self_gap=mean(comparisons) if comparisons else None,
                contacts=len(notes),cycles=len({a['cycle'] for a in plan}),terminal=final)


def main():
    os.chdir(PLAYER)
    import reader
    out={}
    known=json.loads((HERE.parent/'voices/checks.json').read_text())['cases']
    for name,cfg in cases():
        try:
            p=reader.round024(**cfg)
        except reader.NoReading:
            out[name]=dict(failed='No verified reading')
            continue
        result=inspect(p)
        if name in known:
            result['same_as_R023']=known[name]['midi']==result['midi']
        out[name]=result
        print(name,result['phases'],result['compared'],result['cycles'],result.get('same_as_R023'))
    save(HERE/'replay.json',dict(cases=out,manifest=digest(PLAYER/'r024/manifest.json'),
                                plan=digest(HERE/'SUPPLEMENT.md')))


if __name__=='__main__':
    main()
