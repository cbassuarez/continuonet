"""Run after recall_probe167.py. Same four organ presets, same matched reads."""
from collections import Counter
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from recall_probe167 import OUT, PIN, probe, write


def main():
    assert __debug__
    summary=json.loads((OUT/'summary.json').read_bytes())
    assert summary['pin']==PIN and len(summary['organ'])==8
    meta,configs,api=probe.mount('167',PIN)
    assert meta['files']['bridge.py']==json.loads((OUT/'meta.json').read_bytes())['meta']['files']['bridge.py']
    from r167 import named167
    cases=[]
    tally=Counter()
    for control in summary['organ']:
        name,seed=control['name'],control['seed']
        study=probe.trial(api,dict(configs[seed][name],instrument='organ'),name,named167)
        # The assembled, registered result must agree with the direct control.
        assert study['hash']==control['hash']
        for r,s in zip(study['rows'],control['rows'],strict=True):
            assert r['label']==s['label']
            if not r['history']:continue
            tally['returns']+=1
            tally['registrationChanges']+=bool(s['added'])
            tally['addedRankFlags']+=s['added']
            tally['lookups']+=len(r['lookups'])
            for mode in ('noContacts','without'):
                d=r[mode]
                assert d['sameClock'] and d['sameSeed']
                tally[mode+'Change']+=not d['sameNotes']
        cases.append(study)
        print(name,seed,dict(tally),flush=True)
    write('organ_pairs.json',dict(pin=PIN,counts=dict(tally),cases=cases))


if __name__=='__main__':
    main()
