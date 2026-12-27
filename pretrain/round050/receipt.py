"""Cross-check ordinary and dance-specific calls through actual browser playback."""
from pathlib import Path
import sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'round048'))
from confirm import confirm,read,save,digest,sha

def load(key):return read(D/(key+'.json'))

def main():
    result=confirm(D,50,['reader.py','r024/strokes/strokes24.py','r033/pulse33.py',
                   'r050/style50.py','priority.py','legacy06.py'],'continuonet-dance-placement',2)
    info=result['checkpoint']
    key=info['checkpoint']
    assert info['styleInput']=='characterOf.genre' and info['singlePassFinish']
    assert load('aliases')['checkpoint']==key
    assert len(load('aliases')['cases'])==16
    assert load('returns')['pairs']==read(D.parent/'round049/returns.json')['pairs']
    dispatch=load('dispatch/results')
    contrast=load('contrast/results')
    assert dispatch['archive']==info['model']==contrast['archive']
    assert dispatch['adapter']==load('behavior/insertion')['after']
    assert dispatch['bridge']==info['transportBridge']
    assert not any((dispatch['vs_direct'],dispatch['vs_empty'],dispatch['pair_changes']))
    c=dispatch['counts']
    assert c['accepted']==c['empty_accepted']==c['held']==64 and c['same_schedule_old']==62
    assert c['pair_same_schedule']==32 and c['support80']==56
    assert all(v['candidates']==150 for v in dispatch['by_label'].values())
    assert dispatch['by_label']['passacaille']['weights']==0
    for meter,total,changed in [('3/4',80,0),('6/8',80,2),('3/4 extra',24,0)]:
        row=contrast[meter]['counts']
        assert row['approved']==total and row['midi_changed']==changed
    assert load('behavior/insertion')['checked']==192
    ending=load('ending')
    server=D.parents[1]/'dev/serve.py'
    assert ending['server']==digest(server)
    marked=(D/'behavior/finish-insertion.txt').read_bytes()
    actual=server.read_bytes()
    assert actual.count(marked)==1 and sha(actual.replace(marked,b''))==dispatch['adapter']
    assert ending['counts']['total']==156 and ending['counts']['split']==25
    assert [t['keys'] for t in ending['tests'][1:4]]==[[48],[48,60],[48]]
    live=load('live')
    assert ending['session']==info['session']==live['session'] and not live['errors']
    for tag,item in load('takes')['cases'].items():
        page=live['cases'][tag]
        assert page['heard'][0]['midi']==item['sha256']
        assert all(x['style']==item['arm'] for x in page['sent'])
    for genre in ('chaconne','passacaille'):
        page=live['cases'][genre]
        assert all(x['style']==genre for x in page['sent'])
        calls=page['heard']
        assert len(calls)>=3 and calls[-1]['closed'] and calls[-1]['stages']==len(calls)
        for a,b in zip(calls,calls[1:]):assert not a['closed'] and a['after']==b['before']
    for family in ('CP','SG'):
        continuity=load('sources/results')[family]['full']['balanced']
        assert continuity['title_loss']>continuity['pooled_loss']
        loss=load('phase')[family]['fit']['summary']
        assert any(v['all']['named']>v['all']['pooled'] for v in loss.values())
    result.update(dispatch=c,played={name:contrast[name]['counts'] for name in ('3/4','6/8')},
                  endings=ending['counts'],adapter=ending['server'])
    save(D,result)
if __name__=='__main__':main()
