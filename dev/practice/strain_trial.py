"""Check an optional single-cell proposal against complete original issued forms.

Run .venv/bin/python -IB dev/practice/strain_windows.py first, then
.venv/bin/python -IB dev/practice/strain_trial.py
"""
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from strain_windows import OUT, PIECES, SEEDS, STUDY, digest, issue, mount, presets, write


def bypass(spec):
    import pedal_improv, strain_placement
    def untouched(c):
        wrapped=strain_placement.guarded(lambda arg:arg)
        assert wrapped(c) is c
    token=pedal_improv.KEYBOARD.set(False)
    try:
        untouched(spec)  # the viol requests a harpsichord projection
    finally:
        pedal_improv.KEYBOARD.reset(token)
    controls=[dict(instrument='organ'),dict(instrument='viol'),dict(passes=2),
              dict(florid=0),dict(style='courante'),dict(meter='3/2'),
              dict(form=dict(kind='rondeau')),dict(continuation={'keep':1}),
              dict(light=[1]),dict(hands=[[1,0,1,'bare']]),dict(silent=[1])]
    for item in controls:untouched(dict(spec,**item))
    return len(controls)+1


def run(api,info,name,spec):
    import strain_placement
    original=json.loads((OUT/f"{name}-{spec['seed']}.json").read_bytes())
    reports=[]
    with patch.dict(api,{'_form':strain_placement.guarded(api['_form'],reports=reports)}):
        reading=json.loads(json.dumps(issue(api,name,spec,info),allow_nan=False))
    selected=[r for r in reports if r.get('selected')]
    assert len(selected)<=1
    changed=reading['wireSHA256']!=original['wireSHA256']
    assert changed==bool(selected)
    assert reading['contacts']==original['contacts']
    delta=[]
    for k,(old,new) in enumerate(zip(original['sections'],reading['sections'],strict=True)):
        assert all(old[t]==new[t] for t in ('seed','label','first','stop','cut','pause_ms'))
        if old['midiSHA256']==new['midiSHA256']:
            assert old['lines']==new['lines']
            continue
        assert selected and k==selected[0]['strain']
        for a,b in zip(old['lines'],new['lines'],strict=True):
            if a==b:continue
            t=selected[0]
            assert a['slot']==b['slot']==t['slot'] and a['keys']==b['keys']
            assert a['contacts'][:t['index']]==b['contacts'][:t['index']]
            assert a['contacts'][t['index']+2:]==b['contacts'][t['index']+2:]
            j=t['index']
            assert a['contacts'][j]['on']==b['contacts'][j]['on']
            assert a['contacts'][j+1]['off']==b['contacts'][j+1]['off']
            seconds=b['contacts'][j+1]['on']-a['contacts'][j+1]['on']
            assert abs(seconds)>.035 and seconds*t['motion']>0
            delta.append(dict(strain=k,slot=t['slot'],index=j,seconds=seconds,
                              before=a['contacts'][j:j+2],after=b['contacts'][j:j+2]))
    assert len(delta)==len(selected)
    return dict(name=name,seed=spec['seed'],reports=reports,delta=delta,
                old=original['wireSHA256'],new=reading['wireSHA256'],reading=reading)


def main():
    api,files,info=mount()
    results=[]
    for seed in SEEDS:
        configs=presets(api,files,seed)
        controls=bypass(configs['Loure'])
        for name in PIECES:
            r=run(api,info,name,configs[name])
            print(name,seed,[(x['slot'],x['after'],x.get('reason',x.get('motion'))) for x in r['reports']],
                  [x['seconds'] for x in r['delta']],flush=True)
            results.append(r)
    eligible={(v['name'],v['seed'],v['strain'],v['slot'],v['index'],a['after'])
              for v in json.loads((OUT/'windows.json').read_bytes())
              if v.get('before')!='other' for a in v['offers']}
    found={(r['name'],r['seed'],v['strain'],v['slot'],v['index'],v['after'])
           for r in results for v in r['reports']}
    assert found==eligible,found^eligible
    write(OUT/'trial.json',dict(results=results,bypassControls=controls,
                                policy=digest((STUDY/'strain_placement.py').read_bytes()),
                                audit=digest(Path(__file__).read_bytes())))


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Run with assertions enabled')
    main()
