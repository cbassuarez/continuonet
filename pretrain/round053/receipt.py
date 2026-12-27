"""Verify the sealed candidate against the earlier players, the original site and the listening examples."""
from pathlib import Path
import sys
D=Path(__file__).resolve().parent
P=D.parent
L=P.parent/'local'/D.name
sys.path.insert(0,str(D))
from confirm import confirm,read,save,digest

def load(name):return read(D/(name+'.json'))

def main():
    files=['README.md','reader.py','r024/strokes/strokes24.py','r027/memory27.py','r038/answer38.py',
           'r040/return40.py','r042/memory42.py','r053/editions.json','r053/pulses.json','r053/time53.py']
    result=confirm(D,53,files,'continuonet-arrivals',3)
    info=result['checkpoint']
    key=info['checkpoint']
    player=L/info['source']
    archive=player.with_suffix('.zip')
    old=read(P/'round052/routes.json')['info']
    assert info['styleInput']==old['styleInput'] and info['singlePassFinish']
    assert (player/'README.md').read_bytes()==(D/'PLAYER.md').read_bytes()+(L.parent/'round052'/old['source']/'README.md').read_bytes()
    assert digest(player/'r053/editions.json')==digest(P/'round025/dances/sources.json')
    assert digest(player/'r053/pulses.json')==digest(P/'round033/inventory.json')
    compression=load('compression')
    assert compression['after_sha256']==info['model'] and compression['after']==archive.stat().st_size<compression['parent']
    assert compression['files']==info['members']
    assert load('scale/results')['packs']['R052']['zip_sha256']==old['model']
    worker=load('worker')
    assert worker['previous']==result['prior'] and worker['priorSession']==old['session']
    cases=load('takes')['cases']
    for k,c in cases.items():
        parent=k=='source-r053-preserved'
        assert worker['cases'][k]['archive']==c['archive']==(result['prior'] if parent else key)
    assert cases['return-r053-preserved']['status']=='declined'
    assert cases['return-r053-preserved']['reference']==cases['return-r053-preserved']['sha256']
    for k in ('return','ending'):
        row=cases['return-r053-'+k]
        assert row['status']=='played' and row['reference']==cases['source-r053-'+k]['sha256']
    for k in ('panels','timing','returns'):assert load('checks')[k]==read(P/'round052/checks.json')[k]
    replay=load('replay')
    assert (replay['total'],replay['accepted'],replay['timed'])==(512,6,5)
    measured=load('clock')
    assert measured['takes']==175 and measured['observations']==14752
    assert sum(v['n'] for v in measured['panels'].values())==8586
    assert all(v['switched']==0 and v['max_probability_error']<1e-9 for v in measured['panels'].values())
    assert load('answer/summary')['archive']==load('answer/hands')['archive']==info['model']
    joins=load('answer/summary')['Cm']
    assert joins['clean']==joins['targets']==28 and joins['played']==joins['isolated']==11
    assert not any(joins[k] for k in ('outside','decline_changed','earlier','base_diff'))
    assert load('answer/changes')['counts']['declined']==23
    fresh=load('fresh/results')
    check=load('fresh/summary')
    assert fresh['archive']==info['model'] and digest(D/'fresh/panel.json')==fresh['panel']
    assert check['all']['jobs']==32 and check['all']['clean_additions']==4
    assert check['all']['earlier']==check['all']['outside']==check['all']['mismatch']==0
    assert check['all']['arrival_overlap80']==64 and check['retained']['exact_root_across']==48
    sound=load('voices/sound')
    assert sound['checkpoint']==key and not sound['errors']
    assert [p['identicalIntervening'] for p in sound['pairs']]==[33,38]
    assert len(sound['jobs'])==4
    hands=[s for r in load('voices/validation').values() for s in r]
    assert len(hands)==8 and all(x['equal_digest'] and not x['rounding'] for x in hands)
    recording=sound['files']['continuonet-played-returns']
    assert digest(L/'voices/continuonet-played-returns.wav')==recording['sha256']
    web=load('live')
    mirror=load('mirror')
    assert web['session']==info['session'] and not web['errors'] and len(mirror)==len(web['cases'])==8
    for name,stages in mirror.items():
        heard=web['cases'][name]['heard']
        assert len(stages)==len(heard)
        for h,r in zip(heard,stages,strict=True):assert h['midi']==r['midi'] and h.get('after')==r['hand']
        if name in ('descending','passacaille','chaconne'):
            assert len(heard)>=3 and heard[-1]['closed'] and not any(h['closed'] for h in heard[:-1])
    save(D,dict(result,memory=recording,history_changes=measured,arrivals=joins,fresh=check,replay=replay,
                fresh_play=sum(map(len,mirror.values())),compression=compression))
if __name__=='__main__':main()
