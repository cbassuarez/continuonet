"""Bind diagnostic schedules and sound to the served R034 checkpoint, retaining every earlier link."""
from pathlib import Path
from hashlib import sha256
import json
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
read=lambda p:json.loads(p.read_bytes())
get=lambda f:read(HERE/(f+'.json'))
LOCAL=ROOT/'local/round035'
def main():
    accepted=read(HERE.parent/'round034/receipt.json')['checkpoint']
    uid=accepted['checkpoint']
    name='player-'+uid[:12]
    parent=ROOT/'local/round034'
    for item in ('results','pilot','panel','takes','organ','sound'):
        doc=get(item)
        if item=='results':assert doc['archive']==accepted['model']
        elif item=='pilot':assert doc['pins']['checkpoint']==uid
        elif item=='panel':
            for k,v in doc['pins'].items():
                p=(parent/k if k.endswith('.zip') else HERE.parent/'round028'/k if k=='frozen.json' else HERE/k)
                assert sha256(p.read_bytes()).hexdigest()==v
        else:assert doc['checkpoint']==uid
    panel=get('panel')
    assert len(panel['results'])==96 and [panel['summary'][k]['all'] for k in ('base','release','earlier')]==[65,65,82]
    assert not any(r.get('declined') or r.get('skipped') for r in panel['results'])
    assert all(not r['selected'] for r in (case['trial'] for case in get('pilot')['cases']))
    organ=get('organ')
    assert organ['session']==accepted['session'] and len(organ['pairs'])==2
    for r in organ['pairs']:
        assert r['before']['peak']<1e-5 and r['before80']['peak']>=1e-5
        for k in ('approach','arrival'):assert r[k]['peak']>max(.001,100*r[k]['nullPeak'])
    here=LOCAL/'takes-study'
    bank=get('takes')
    sound=get('sound')
    assert set(sound['codec'])==set(bank['cases']) and len(sound['gestures'])==4
    index=read(parent/('takes-'+name)/'links.json')
    extra=read(here/'links.json')
    assert extra['checkpoint']==index['checkpoint']==uid
    assert extra['takes']==bank['fragments']
    assert len(index['takes'])==143 and len(extra['takes'])==8
    assert index['takes'].keys().isdisjoint(extra['takes'])
    for tag,case in bank['cases'].items():
        assert sha256((here/(tag+'.mid')).read_bytes()).hexdigest()==case['sha256']
        assert panel['results'][case['index']][tag.rsplit('-',1)[1]]['midi']==case['sha256']
    for tag,rows in bank['earlier'].items():
        (x,y),=rows
        a,b=x[0].copy(),y[0].copy()
        assert a.pop('finger')==3 and b.pop('finger')==1 and a==b and a['pitch']==63
    for row in sound['gestures']:
        assert row['pre']<1e-5 and row['peak']>max(.001,100*row['nullPeak'])
    index['takes'].update({'prepare-'+k:v for k,v in extra['takes'].items()})
    index['notes']+=extra['notes']
    index['maxErrorMs']=max(index['maxErrorMs'],extra['maxErrorMs'])
    combined=LOCAL/'links.json'
    combined.write_text(json.dumps(index,indent=1)+'\n')
    digest=lambda f:sha256(f.read_bytes()).hexdigest()
    result=dict(player=name,checkpoint=uid,examples=len(index['takes']),notes=index['notes'],
        rounding_ms=index['maxErrorMs'],links=digest(combined),summary=panel['summary'],
        pins={k:digest(HERE/k) for k in ('organ.json','sound.json','results.json','pilot.json',
              'panel.json','takes.json','line/results.json','examples.py','organ.mjs','verify.py')})
    (HERE/'receipt.json').write_text(json.dumps(result,indent=1)+'\n')
    print(result['examples'],result['notes'],result['rounding_ms'])
if __name__=='__main__':main()
