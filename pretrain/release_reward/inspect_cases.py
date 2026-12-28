"""Post-hoc verification of one late label and one logged-head/output mismatch."""
from pathlib import Path
from unittest.mock import patch
import sys
import json
import ablate

def inspect_case(r):
    case=r['request']
    outcomes={}
    for arm in ('stock','zero'):
        with patch.object(ablate.play, 'selected', ablate.play.selected if arm=='stock' else ablate.play.blank):
            p=ablate.reader.chains(**case)
        result=ablate.measure(p,case)[0]
        assert result==r[arm]
        outcomes[arm]=p
        for i,(row,heard) in enumerate(zip(p['trajectory'], result['observed'])):
            if row['observed']!=heard:
                print(arm,'seed',case['seed'],'bass position',i+1,'logged',row['observed'],'played',heard,
                      'modes',[(n['kind'],n['hand']) for n in p['actions'] if n['event']==i])
    s,z=outcomes['stock'],outcomes['zero']
    if r['stock']['proposals']==r['zero']['proposals']:
        print('seed',case['seed'],'committed decisions match')
        print('donors identical', [row['donor'] for row in s['trajectory']]==[row['donor'] for row in z['trajectory']])
        for i,(x,y) in enumerate(zip(s['trajectory'],z['trajectory'])):
            if x['mpb']!=y['mpb']: print('first changed tempo',i+1,x['mpb'],y['mpb']);break
        for i,(x,y) in enumerate(zip(s['actions'],z['actions'])):
            if x!=y: print('first changed key',i+1,x,y);break
        print('counterpart differences', [k for k in s['round024'] if str(s['round024'][k])!=str(z['round024'].get(k))])
        for arm,p in outcomes.items():
            print(arm,p['mr06'].get('choice'),str(p['round024'].get('performance54',''))[:150])

if __name__=='__main__':
    doc=json.loads((Path(__file__).parent/'observations.json').read_bytes())
    ablate.attach(Path(sys.argv[1]).resolve())
    for r in doc['rows']:
        if r['request']['seed'] in (637242,637276):
            inspect_case(r)
