"""Check the archived joins, fresh page schedules, prior seeds and supplemental studies."""
from hashlib import sha256
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent
LOCAL=HERE.parents[1]/'local'
def read(name):
    return json.loads((HERE/(name+'.json')).read_bytes())
def digest(name):
    return sha256((HERE/(name+'.json')).read_bytes()).hexdigest()

def evidence(checkpoint):
    live,split=read('live'),read('playback')
    whole,replay=read('whole'),read('whole-playback')
    schedules=read('counts/schedule')
    session=schedules['info']
    assert session['model']==checkpoint['model']==schedules['both']['player.zip']
    assert session['bridge']==checkpoint['bridge']==schedules['both']['bridge.py']
    assert whole['checkpoint']==session['checkpoint']==checkpoint['checkpoint']==live['checkpoint']
    assert whole['session']==session['session']!=live['session']==schedules['original']==checkpoint['session']
    assert session['wholeScoreLimit']==whole['limit']==32
    assert split['source']==digest('live') and replay['source']==digest('whole')
    assert [r['passes'] for r in schedules['rows']]==[8,1,7,1,1]
    assert schedules['rows'][-1]['text'].endswith('A2*3')
    handoff=read('handoff/results')
    assert handoff['reference']==digest('playback')
    assert split['retry']==replay['retry'] and replay['retry']['seed']==28004
    assert split['joins']['minor']['violations'][0]['midi']==74
    totals={}
    for k,pc in [('major',11),('minor',10)]:
        pair=live['scores'][k]['winners']
        old=split['joins'][k]
        assert not old['solution'] and not old['original_fingers']
        full=whole['scores'][k]
        assert len(pair)==2 and len(full['winners'])==1
        x,=whole['matched'][k]['winners']
        assert x['config']==dict(pair[0]['config'],passes=3,finish=pair[1]['config']['finish'])
        assert x['sha256']==handoff['results'][k]['control']['midi']==replay['matched'][k][0]['midi']
        assert x['seed']==pair[0]['seed']
        for r in [replay,replay['matched']]:
            q=r['joins'][k]
            assert q['original_fingers'] and q['solution'] and q['keys'] and not q['truncated']
            assert q['seconds_error']<1e-6
            assert [a['event'] for a in r[k][0]['approaches']]==[3,7,11]
        assert all(not r['faults'] for r in replay[k][0]['approaches'])
        assert all(r['bass'] and r['held'] and {p%12 for p in r['thirds']}=={pc} for r in full['arrivals'])
        audio=full['audio']
        assert len(audio['scheduled'])==replay['joins'][k]['contacts']==audio['contacts']
        assert audio['error']<1e-8 and audio['closed']
        totals[k]=dict(seed=replay[k][0]['seed'],contacts=audio['contacts'],ending=audio['finish'][0],
                       matched_seed=x['seed'],matched_faults=[a['event'] for a in replay['matched'][k][0]['approaches'] if a['faults']])
    assert totals['major']['matched_faults']==[7] and not totals['minor']['matched_faults']
    control=read('counts/results')
    assert control['archive']==session['model'] and control['bridge']==session['bridge']
    assert len(control['cases'])==17 and all(r['keys'] and r['fingers'] and r['success'] for r in control['cases'])
    streamed=read('stream/results')
    assert streamed['checkpoint']==live['checkpoint']
    assert read('stream/checks')['source']==digest('stream/results')
    assert streamed['total']['played']==36
    prepared=read('anticipation/results')
    assert prepared['archive']==session['model']
    assert set(prepared['passed']['strict'])=={'whole','25','95'}
    draws=read('withdrawal/results')
    new=read('withdrawal/confirmation')
    freeze=read('withdrawal/frozen')
    for k,v in freeze['files'].items():
        assert sha256((HERE/'withdrawal'/k).read_bytes()).hexdigest()==v
    assert new['frozen']==digest('withdrawal/frozen') and draws['code']==freeze['files']['offer.py']
    assert len(draws['rows'])==19 and sum(draws['space']['passed'].values())==5
    assert len(new['rows'])==len(freeze['cases'])==96 and new['withdrawals']==9 and not new['declined']
    assert new['space']['accepted']==[1] and not new['unrestricted']['accepted']
    assert all(not q['space']['lost'] and q['outside_before'] for q in draws['rows']+new['rows'] if q.get('space',{}).get('accepted'))
    signal,=read('withdrawal/sound')['gestures']
    take=read('withdrawal/takes')
    assert take['cases'][signal['b']]['sha256']==draws['rows'][0]['space']['midi']
    assert signal['pre']<1e-5 and signal['peak']>max(.001,100*signal['nullPeak'])
    key=session['session'][:12]
    figures=json.loads((LOCAL/'round022/figures'/key/'results.json').read_bytes())
    assert figures['manifest']==session and not figures['errors'] and len(figures['results'])==36
    assert all(r['events'] and r['keys'] for r in figures['results'])
    controls={}
    for label in ['Descending tetrachord','Chromatic lament','custom']:
        page=json.loads((LOCAL/'round022/play'/key/(label+'.json')).read_bytes())
        assert page['manifest']==session and not page['errors'] and page['segments']
        rms=max(r['rms'] for r in page['frames'] if r['keys'])
        assert rms>.001
        controls[label]=dict(segments=len(page['segments']),notes=len(page['notes']),peak=rms)
    inputs=('live','playback','whole','whole-playback','counts/schedule','counts/results','handoff/results',
            'handoff/controls','stream/results','stream/checks','anticipation/results','withdrawal/results',
            'withdrawal/frozen','withdrawal/confirmation','withdrawal/takes','withdrawal/sound')
    return dict(session=session['session'],fresh=totals,controls=controls,figures=len(figures['results']),
                stream=streamed['total']['at_most'],inputs={k:digest(k) for k in inputs})


if __name__=='__main__':
    print(evidence(read('receipt')['checkpoint'])['fresh'])
