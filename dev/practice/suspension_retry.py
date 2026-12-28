"""Verify the last-resort adapter against previously issued readings."""
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
os.environ.update(CONTINUONET_ROUND='120', CONTINUONET_SPEAK='2', CONTINUONET_BOW_RHYTHM='1',
                  CONTINUONET_SLUR='1', CONTINUONET_ENTRANCE='2')
from passage_audit import load, LOCAL
from viol_time_panel import forms

OUT=LOCAL/'bow_slur'


def play(api,spec):
    return json.loads(api['realize'](json.dumps(spec)))


def main():
    api,info=load(None)
    print(info,flush=True)
    import preview
    with patch.object(preview,'LAST_RESORT',False),patch.object(preview,'ENTRANCE',False):
        original,base=load(None)
    assert base['checkpoint']==info['checkpoint']
    presets=forms(api)
    summary=dict(**info,baseline=base['session'],recovered={},intact=[],fresh=[])
    for kind in ('viol','harpsichord','organ'):
        cfg,expected,_=json.loads((OUT/f'proof_{kind}.json').read_text())
        assert cfg['seed']==71128
        r=play(api,cfg)
        assert r==expected, (kind,r.get('error'),r.get('sha256'))
        summary['recovered'][kind]=r['sha256']
        print('Recovered',kind,r['sha256'],flush=True)
        for seed in (71102,71107):
            spec=dict(cfg,seed=seed)
            control=play(original,spec)
            assert 'error' not in control, control.get('error')
            actual=play(api,spec)
            assert actual==control, (kind,seed,control['sha256'],actual.get('sha256'))
            print('Preserved',kind,seed,len(actual['notes']),flush=True)
            summary['intact'].append([kind,seed,actual['sha256'],len(actual['notes'])])
    old=json.loads((OUT/'issued_fresh.json').read_text())
    assert list(old['misses'])==['71128/Sarabanda']
    for name,receipt in old['readings'].items():
        seed,preset=name.split('/',1)
        r=play(api,dict(presets[preset],seed=int(seed),instrument='viol'))
        assert r.get('sha256')==receipt['sha256'] and r['notes']==receipt['notes'],name
        summary['fresh'].append([name,r['sha256']])
    assert len(summary['fresh'])==50
    (OUT/'retry.json').write_text(json.dumps(summary,indent=1)+'\n')
    print('Kept all 50 earlier readings')


if __name__=='__main__':
    main()
