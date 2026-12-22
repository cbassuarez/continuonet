"""Offline smoke check for both inference editions."""
import play,assess10,assess15,ear20,panel19,sound19,keyaudit,record,proof10,check_media
from pathlib import Path
import numpy as np
import json,sys,hashlib
def check(prepare=False,audio=False):
    opts=panel19.exercise()
    short=play.perform('53 6 6 6 7 53',key='C',seed=19)
    assert short['bass_inferred']and short['right']=='ornaments'
    assert short['temperament']['reference_hz']==415
    assert len(short['voicelines'])==6 and short['voicelines'][1]['choice20']['observed']==1
    assert short['voicelines'][0]['choice20']['observed']==0
    previous=play.perform('53 6 6 6 7 53',key='C',seed=19,right='continuo')
    old=hashlib.sha256(assess10.encode(previous)).hexdigest()
    assert old=='5cee3b04139d1b7059918558d9102ff8fef0f59150d6300a9451dfb9eef38892'
    ground=play.perform('C3:53*2 B2:6 | A2:6 B2:6 G2:7',passes=5,finish='C3:53*3',instrument='organ',seed=32,bpm=83)
    assert ground['voicelines'][-1]['choice20']['observed']==25 and len(ground['plans'])==5
    primary=play.perform(**opts)
    result={'v19':old}
    for name,p in [('short',short),('ground',ground),('sixths',primary)]:
        data=assess10.encode(p);stats=assess15.audit(p,p['right'])['stats']
        assert not any(stats[k]for k in ('no_fingering','missing','hard','cadential_gaps','hammer_pairs','under_145ms','reset_under_48ms'))
        recorded=[r['heard20']['beats']for r in p['voicelines']]
        assert all(sum(map(len,recorded[:j]))==r['choice20']['alternations'] for j,r in enumerate(p['voicelines']))
        result[name]=dict(sha256=hashlib.sha256(data).hexdigest(),stats=stats,ear=ear20.analyze(data)['summary'])
    result['sounded']=sound19.verify(data)
    assert not result['sixths']['ear']['floor_plateau']
    if prepare:record.export(primary,'sixths')
    if Path('listening/sixths.mid').exists():
        assert data==Path('listening/sixths.mid').read_bytes()
        result['replay']=proof10.check('sixths',opts)
        obj=json.load(open('results/sixths.json'))
        result['midi']=check_media.check_midi(Path('listening/sixths.mid'),obj)
        if audio:result['audio']=check_media.check_audio(Path('listening/sixths.mp3'),obj,result['midi']['expected_seconds'])
    if prepare:Path('results/check20.json').write_text(json.dumps(result,indent=1))
    else:
        ref=json.load(open('results/check20.json'))
        for name in ['short','ground','sixths']:assert result[name]['sha256']==ref[name]['sha256']
    print('Verified',list(result),result['sixths']['sha256'],flush=True)
if __name__=='__main__':
    assert __debug__
    check('--prepare' in sys.argv,'--audio'in sys.argv)
