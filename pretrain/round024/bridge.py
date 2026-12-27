"""Verify SHA-pinned site adapter, four overlapping clients, figure palette and edit schedules."""
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
LOCAL=ROOT/'local'
sys.path.insert(0,str(HERE.parent/'round023/validation'))
import reuse
import palette


def exercises(bridge):
    parent=json.loads((LOCAL/'round023/validation/50e43788b5e3-palette.json').read_bytes())
    counts=Counter()
    for row in parent['rows']:
        cfg=row['config']
        line=cfg['text']+' '+(cfg.get('finish') or '')
        flags=bridge['readable'](line,cfg['key'])
        assert all(flags) and flags==row.get('flags',flags)
        result=json.loads(bridge['realize'](json.dumps(cfg)))
        assert 'error' not in result,(row['label'],result.get('error'))
        assert result['seed']==cfg['seed']==row['seed']
        assert result['sha256']==row['midi'] and palette.audit.digest(result['notes'])==row['schedule']
        counts[row['group']]+=1
    c=dict(parent['rows'][0]['config'],text='C3*1 G2:22*2 C3:53*1')
    assert bridge['readable'](c['text'],c['key'])==[True,False,True]
    invalid=json.loads(bridge['realize'](json.dumps(c)))
    assert invalid.get('note')==1 and 'error' in invalid
    return counts


def run(player):
    archive=player.with_suffix('.zip')
    bank=LOCAL/'round023/validation/50e43788b5e3-full-modes.json'
    index=json.loads((LOCAL/'round024'/('ledger-'+player.name)/'index.json').read_bytes())
    report=index['summary']
    prior=json.loads((HERE.parent/'round023/parity.json').read_bytes())
    source=(Path(os.environ.get('CONTINUONET_SITE',ROOT.parent/'cbassuarez.github.io'))/
             'public/labs/continuonet/bridge.py').read_bytes()
    assert report['model']==player.name
    assert sha256(source).hexdigest()==prior['bridge']
    assert sha256(archive.read_bytes()).hexdigest()==report['archive']
    assert sha256(bank.read_bytes()).hexdigest()==report['source']
    data=json.loads(bank.read_bytes())
    assert data['model']==prior['model'] and len(data['rows'])==175
    changes=[]
    for row,actual in zip(data['rows'],index['rows'][:175],strict=True):
        assert (row['panel'],row['label'])==(actual['panel'],actual['name'])
        if actual['seed']!=row['out']['seed']:
            assert actual['seed']==row['config']['seed'] and actual['coverage']
            changes.append(row['label'])
            row['out'].update(seed=actual['seed'],sha256=actual['sha256'],seconds=actual['seconds'])
        elif actual['sha256']!=row['out']['sha256']:
            assert actual['mode'] in ('choose','cross','thin','shift','breath')
            changes.append(row['label'])
            row['out']['sha256']=actual['sha256']
    with TemporaryDirectory() as tmp:
        with ZipFile(archive) as z:
            z.extractall(tmp)
        start=os.getcwd()
        os.chdir(tmp)
        sys.path.insert(0,tmp)
        try:
            bridge={}
            exec(compile(source,'bridge.py','exec'),bridge)
            info=reuse.check(data['rows'],bridge)
            palette_counts=exercises(bridge)
            assert bridge['reader'].round024 is bridge['reader'].chains
        finally:
            sys.path.pop(0)
            os.chdir(start)
    result=dict(archive=report['archive'],bridge=prior['bridge'],model=player.name,
                differences_vs_r023=changes,exact_palette=palette_counts,against_direct=info)
    (HERE/'bridge.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result)


if __name__=='__main__':
    run(Path(sys.argv[1]).resolve())
