"""Check the cause of the changed handoffs after freezing the new exercise results."""
import json,sys
from hashlib import sha256
from pathlib import Path

D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'round042'))
from runner import init

def load(f):return json.loads(f.read_bytes())
def digest(f):return sha256(f.read_bytes()).hexdigest()

def main(player):
    tests=D/'unseen'
    frozen=load(tests/'frozen.json')
    assert digest(tests/'panel.json')==frozen['panel']
    cfg=load(tests/'panel.json')
    main=load(tests/'results.json')
    contrast=load(tests/'posthoc.json')
    assert contrast['primary']==digest(tests/'results.json')
    assert contrast['archive']==digest(player.parent.parent/'round043/player-5e8929a885f9.zip')
    archive=digest(player.with_suffix('.zip'))
    assert archive==main['pins']['archives'][player.parent.name+'/'+player.name]
    report=player.parent/'unseen'/(player.name+'.json')
    assert digest(report)==main['pins']['captures'][1]
    stored=load(report)['results']
    rows=[]
    reader=init(player)
    from r044 import back44
    for pair,test in zip(main['details'],contrast['rows'],strict=True):
        i=pair['index']
        assert i==test['index']
        p=reader.chains(**cfg[i]['cfg'])
        reader.verified44(p)
        trace=p['round024']
        assert trace['sha256']==stored[i]['midi']
        new=trace.get('back44')
        if test['same44']:
            assert not new and test['midi']==trace['sha256'] and not test['lost43']
        else:
            assert new and not new.get('unresolved') and test['midi'] in new['discarded']
            assert sorted(new['directions'])==sorted(tuple(x[1:]) for x in test['lost43'])
            assert not back44.lost(p,new['protected'])
            assert test['lost43']==test['recovered']
        rows.append(dict(index=i,sha256=trace['sha256'],back44=new))
    assert sum(len(r['back44']['directions']) for r in rows if r['back44'])==7
    data=dict(archive=archive,primary=contrast['primary'],contrast=digest(tests/'posthoc.json'),rows=rows)
    (D/'directions.json').write_text(json.dumps(data,indent=1)+'\n')
    print('Confirmed direct rejections in', [r['index'] for r in rows if r['back44']])
if __name__=='__main__':main(Path(sys.argv[1]).resolve())
