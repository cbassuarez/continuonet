"""Check cached R039 capture internally without exposing any held-out outcomes."""
from collections import Counter
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from capture import HERE,LOCAL,PINS,arrivals,checked,digest,fp,inspect,jobs,phase

BASE=LOCAL/'player-4229d35dfbfe.json'


def load(expected=None):
    panel,manifest=jobs()
    raw=checked(BASE,expected) if expected else BASE.read_bytes()
    doc=json.loads(raw)
    assert doc['panel']==manifest['panel']
    assert doc['archive']==PINS['round039/player-4229d35dfbfe']
    assert doc['method']==digest((HERE/'capture.py').read_bytes())
    roles=Counter()
    for i,(item,row) in enumerate(zip(panel,doc['results'],strict=True)):
        info=manifest['designs'][item['design']]
        assert row['index']==i and row['status'] in ('played','declined')
        assert arrivals(item)==info['arrivals']
        roles.update(phase(item,j) for j in info['arrivals'])
        assert json.loads(json.dumps(inspect(item,row)))==row['audit']
        if row['status']=='declined':
            assert row['reason']
            continue
        assert row['keyboard'] and row['assigned'] and row['ledger']
        assert row['initial']['midi']==row['ground']['source']
        assert row['initial']['registration']==row['score']['registration']
        assert row['midi']==row['audit']['midi']
        assert row['fingers']==fp(row['assignments'])
        assert len(row['structure'])==len(row['initial']['structure'])==info['positions']
        assert [x['slot'] for x in row['audit']['joins']]==info['arrivals']
        assert set(row['ground'].get('held',[]))<={j-1 for j in info['arrivals']}
        for r in row['audit']['joins']:
            j=r['slot']
            assert row['structure'][j]['b']%12==info['root']
            assert row['structure'][j]['d']==info['duration']
            assert r['join']-r['prior']==960*row['structure'][j-1]['d']
            assert r['held']%12==info['root']
            if r['before']:
                assert all(y>x and key>0 for x,y,key,_ in r['before'])
        for name in ('notes','actions','assignments'):
            assert len(row[name])==len(row['notes'])
        assert row['notes']==sorted([a['tick'],a['end'],a['pitch'],a['track']] for a in row['assignments'])
    assert roles==manifest['roles']
    return panel,doc['results'],dict(panel=doc['panel'],archive=doc['archive'],capture=doc['method'],
                                    observations=digest(raw),checker=digest(Path(__file__).read_bytes()))


if __name__=='__main__':
    _,_,pins=load(sys.argv[1] if len(sys.argv)>1 else None)
    print('Verified observations',pins['observations'])
