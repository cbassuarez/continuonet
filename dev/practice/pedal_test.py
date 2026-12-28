"""Verify the two reductions and contact policy before and after the browser clock."""
import json
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from leonarda_hand_audit import request, audit, bridge, archived_policy


def proof(folder, instrument):
    if not folder:
        return None
    d=json.loads((HERE.parents[1]/'local/instrument_practice'/folder/'pedal.json').read_text())
    assert d['session'].startswith(folder) and not d['errors']
    return d['presets'][instrument]


def run(before=None, after=None):
    scores=json.loads(subprocess.check_output(['node', HERE/'catalog_test.mjs', '--scores'],
                                             cwd=HERE.parents[1]))
    leonarda=scores['Isabella Leonarda, Sonata duodecima']
    old=dict(request(),seed=71111)
    api=bridge()
    policy=api['pedal']
    assert not policy.opening(dict(old,silent=[1]))
    assert not policy.opening(dict(old,hands=[[1,0,1,'bare']]))
    assert not policy.opening(dict(old,style='folia'))
    assert not policy.opening(dict(old,section=True))
    assert not policy.opening(dict(old,text='D3*4 | D3*4 | C3*4'))
    assert not policy.opening(dict(old,text='D3*1 D3*1 D3*1 C3*1'))
    assert len(policy.opening(leonarda))==10
    with archived_policy(api):
        original=audit(api,old,browser=proof(before,'harpsichord'))
        if 'pedal_improv' not in api:
            assert original['sha256'].startswith('fb130736e17d51ff')
        assert original['rightAttacks']==[3,0,0,0,0]
    if 'pedal_improv' in api:
        with patch.object(api['pedal_improv'],'propose',return_value=None):
            renewed=audit(api,old)
        assert renewed['sha256'].startswith('5a15a039194a')
    else:
        renewed=audit(api,old)
    assert all(renewed['rightAttacks'])
    print('Archived reduction, same seed. Before and after release planning',
          original['rightAttacks'],renewed['rightAttacks'],flush=True)
    if 'pedal_improv' in api and after:
        data=json.loads((HERE.parents[1]/'local/instrument_practice'/after/'plain-pedal.json').read_text())
        assert data['session'].startswith(after) and not data['errors']
        trial=audit(api,old,browser=data)
        assert len(data['opening']['extra'])>1
        assert sum(trial['rightAttacks'])>sum(renewed['rightAttacks'])
        print('Learned movement over the old reduction',trial['rightAttacks'],trial['sha256'])
    for instr in ('harpsichord','organ'):
        gaps=[]
        for seed in (71111,71102,71103,71107,71128,71136,1377,42017):
            c=dict(leonarda,instrument=instr,seed=seed)
            d=audit(api,c,revised=True,browser=proof(after,instr) if seed==71111 else None)
            assert d['requested']==d['played'], (instr,seed,d['played'])
            # In each bar the changing note and its response must be struck.
            rh=[x for x in d['contacts'] if x['hand']=='R']
            for bar,pc,target in [(3,1,5),(4,10,9),(5,1,5)]:
                pitches=[n['midi']%12 for n in rh if n['bass']==bar]
                assert pc in pitches and target in pitches[pitches.index(pc)+1:], (instr,seed,bar,pitches)
            assert all(n['midi']<72 for n in rh)
            gaps.append(d['longestRightAttackGap'])
            if seed==71111:
                print(instr, d['sha256'],d['verifiedContacts'],'contacts',d['rightAttacks'],
                      d['carriedRightKeys'],'gaps',gaps,'seconds',flush=True)
                print([(n['midi'],n['on'],n['off']) for n in rh],flush=True)
                assert d['rightAttacks'][1]==int(instr=='harpsichord')
                assert d['carriedRightKeys'][1]>=2
        print(instr,len(gaps),'readings, maximum gap',max(gaps),flush=True)


if __name__=='__main__':
    run(*sys.argv[1:])
