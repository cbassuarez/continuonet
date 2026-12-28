"""Explain every inherited R119 control change, including harmony with ornamentation off."""
from pathlib import Path
from collections import Counter
from unittest.mock import patch
import json,sys
D=Path(__file__).resolve().parent
P=D.parent
sys.path[:0]=[str(P/'round119'),str(P/'round115')]
from controls119 import tests,run,L,detail,save

def packet(v):
    data=json.loads((L/f'{v}-controls.json').read_bytes())
    assert data['checkpoint']==json.loads((P/f'round{v}/candidate.json').read_bytes())['checkpoint']
    return data

def test():
    early,before,actual=map(packet,('117','165','172'))
    assert before['notation']==actual['notation']==early['notation']
    assert before['upbeat']==actual['upbeat']
    assert set(before['cases'])==set(actual['cases'])==set(dict(tests()))
    spec=run.init('172')
    from r168 import plain168
    import reader
    changed={};stats=Counter()
    for tag,c in tests():
        name=tag.split('-')[-1]
        x,y,z=[v['cases'][tag]for v in (early,before,actual)]
        assert x['figures']==y['figures']==z['figures']
        stats.update([name])
        if name in ('zero','light','fixed','meter'):
            assert not any(z[k]for k in ('lines','touch','marks'))
            assert x['midi']==y['midi']
        if z['midi']==y['midi']:continue
        # This comparison intervenes exclusively on structural grip acceptance.
        with patch.object(plain168,'substituted',return_value=False):old=reader.chains(**c)
        new=reader.chains(**c)
        assert plain168.substituted(old)and not plain168.substituted(new)
        assert old['seed']==new['seed']==c['seed']and old['bass']==new['bass']
        assert json.loads(json.dumps(detail(old,c)))==y
        assert json.loads(json.dumps(detail(new,c)))==z
        assert not any(v.get('couple170')or v.get('bar169')for p in (old,new)for v in p['voicelines'])
        def shapes(p):
            return [[i,s['b'],list(s['voicing'])]for i,s in enumerate(p['structure'])
                    if s['role']=='_'and s['b']%12==0 and set(s['pcs'])=={0,4,7}]
        a,b=map(shapes,(old,new))
        assert any(any(m%12==9 for m in g)for i,bass,g in a)
        assert all(all(m%12 in (0,4,7)for m in g)for i,bass,g in b)
        changed[tag]=dict(before=a,after=b,parent=y['midi'],corrected=z['midi'])
        stats.update([name+'Corrected'])
    assert set(changed)=={'Am7-sicilienne-'+name for name in ('light','zero','fixed','meter')}
    return dict(checkpoint=spec['checkpoint'],controls=stats,changes=changed,
                notation=actual['notation'],upbeat=actual['upbeat'])

if __name__=='__main__':
    data=test()
    if '--write'in sys.argv:save(D/'controls.json',data)
    assert data==json.loads((D/'controls.json').read_bytes())
    print(data['controls'])
