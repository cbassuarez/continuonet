"""Small original controls for historical hands, unisons and ambiguous evidence."""
from copy import deepcopy
import json
from voices24 import annotate, audit


def controls():
    slots = [dict(t=0,d=1,b=48,voicing=(64,67,72),degrees={3:4,5:7,8:0},role='53'),
             dict(t=1,d=1,b=50,voicing=(62,67,69),degrees={1:2,4:7,5:9},role='4'),
             dict(t=2,d=1,b=50,voicing=(62,66,69),degrees={1:2,3:6,5:9},role='53')]
    def key(m,i,end,kind='spread',hand='R'):
        return dict(m=m,i=i,on=i,end=end,kind=kind,hand=hand,bass=int(kind=='bass'))
    register = [key(48,0,.97,'bass','L'),key(67,0,2,'resolution'),key(62,1,2.94),
                key(66,2,2.95,'resolution'),key(60,0,.93,'octave','L')]
    p = dict(structure=slots,actions=register,counterpoint={'required_motion':[[1,2,7,6,1]]},
             voicelines=[dict(slot=0,grip=(64,67,72),voices=[[],[(67,0,960)],[]]),
                         dict(slot=1,grip=(62,67,69),voices=[[(62,960,1920)],[(67,960,1920)],[]]),
                         dict(slot=2,grip=(62,66,69),voices=[[],[(66,1920,2832)],[]])])
    original=deepcopy(p)
    rows=annotate(p)
    assert p==original and rows==annotate(json.loads(json.dumps(p)))
    assert rows[0]['voice']=='bass'
    assert rows[1]['voice']==rows[3]['voice']=='v1'
    assert rows[1]['role']=='preparation' and 'suspension' in rows[1]['roles']
    assert rows[3]['role']=='resolution'
    assert rows[1]['holds']==[1] and rows[2]['holds']==[2]
    assert 'resolution' not in rows[1]['roles']
    assert rows[4]['voice'] is None and rows[4]['role']=='doubling'
    assert any(l['kind']=='resolution' and l['to']==3 for l in rows[1]['links'])
    for mutation in ('octave','missing','stale'):
        q=deepcopy(p)
        if mutation=='octave': q['actions'][3]['m']+=12
        if mutation=='missing': del q['actions'][3]
        if mutation=='stale': q['structure'][2]['voicing']=(62,78,81)
        report=audit(q)
        assert report['unresolved'],mutation
        assert not any('resolution' in r['roles'] for r in report['rows'])
    q=deepcopy(p)
    q['actions'][1]['end']=1
    q['actions'].append(key(67,1,2))
    rows=annotate(q)
    assert rows[1]['holds']==[] and 'preparation' not in rows[1]['roles']
    assert 'preparation' not in rows[-1]['roles'] and 'suspension' not in rows[-1]['roles']
    q=deepcopy(p)
    q['structure'][1]['voicing']=(67,67,69)
    q['voicelines'][1]['grip']=(67,67,69)
    rows=annotate(q)
    assert rows[1]['voice'] is None and rows[1]['voices']==['v0','v1']
    q=deepcopy(p)
    q['voicelines'][0]['voices']=[[],[],[(67,0,960)]]
    assert annotate(q)[1]['status']=='ambiguous'
    q=deepcopy(p)
    q['actions'].append(dict(key(65,0,.7,'practice'),on=.5))
    q['voicelines'][0].update(keys=[65],onsets=[480],rank=1)
    assert annotate(q)[-1]['voice']=='v1' and annotate(q)[-1]['role']=='ornament'
    q['voicelines'][0]['onsets']=[479]
    assert annotate(q)[-1]['status']=='unknown'
    reverse=annotate(dict(p,actions=register[::-1]))[::-1]
    assert [r['voice'] for r in reverse]==[r['voice'] for r in annotate(p)]
    assert any(l['kind']=='resolution' and l['to']==1 for l in reverse[1]['links'])
    double = dict(structure=[
        dict(t=0,d=1,b=48,voicing=[60,64,67],degrees={3:4,5:7,8:0},role='53'),
        dict(t=1,d=1,b=41,voicing=[57,64,67],degrees={3:9,7:4,9:7},role='7'),
        dict(t=2,d=1,b=41,voicing=[57,62,65],degrees={3:9,6:2,8:5},role='6')],
        actions=[key(64,0,2),key(67,0,2),key(62,2,2.96),key(65,2,2.96)])
    report=audit(double)
    assert [r['role'] for r in report['rows']]==['preparation','preparation','resolution','resolution']
    assert not report['unresolved']
    double['actions'].pop()
    report=audit(double)
    assert len(report['unresolved'])==1 and report['unresolved'][0]['degrees']==[9,8]
    print('Passed holds, reattacks, unisons, missing notes, changed octaves, stale logs and action order.')


if __name__=='__main__':
    controls()
