"""Follow up the ten position changes, then re-read every changed MIDI pair."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from observe import *
from confirm27 import freeze

LOCK='94a2e3ad18ded85a105070b68b08bcf5bf8d72118cdc155aa4f8ec098067e1aa'


def replay_inversions():
    path=OUT/'cue.json'
    assert digest(path)==json.loads((HERE/'cost.json').read_bytes())['raw']
    data=json.loads(path.read_bytes())
    rows=[]
    for q in data:
        focus=[x for x in q['rows'] if x['inversion']]
        if not focus:
            continue
        p=reader.round026(**q['cfg'])
        ledger=reader.performance(p)
        assert ledger['midi']==q['sha']
        for x in focus:
            v=p['voicelines'][x['slot']]
            prior=v['previous_grip']
            guide=p['structure'][x['slot']]['voicing']
            actual=ledger['joins'][x['event']-1]['R']
            assert sorted(m%12 for m in prior)==sorted(m%12 for m in guide)
            assert abs(centre(guide)-centre(actual['before']))<abs(centre(prior)-centre(actual['before']))
            assert abs(actual['shift'])<abs(centre(prior)-centre(actual['before']))
            rows.append(dict(name=q['name'],seed=q['cfg']['seed'],sha=q['sha'],event=x['event'],phase=x['phase'],
                        previous=list(prior),guide=list(guide),posture=actual['after'],
                        rank_change=any((a-b)%12 for a,b in zip(prior,guide,strict=True)),
                        sounded=tuple(guide)==tuple(actual['after']),planned=x['planned'],movement=x['movement']))
    return rows


def pairs(part):
    results=json.loads((HERE/(part+'.json')).read_bytes())
    assert results['lock']==LOCK
    rows=[]
    for r in results['rows']:
        if not r['changed']:
            assert r['original']==r['result']
            continue
        def decode(name):
            path=OUT/(r[name]+'.mid')
            assert digest(path)==r[name]
            raw=keyaudit.decode(path.read_bytes())
            assert keyaudit.scan(*raw)['passed']
            return raw
        (a,clock,q),(b,tempo,res)=decode('original'),decode('result')
        assert clock==tempo and q==res==960
        info=r['report'][0]
        cut=info['cut']
        old,new=sorted(set(a)-set(b)),sorted(set(b)-set(a))
        assert len(old)==len(info['keys'])==len(new)
        assert all(track==2 and tick>=cut for tick,end,m,track in old)
        assert [(t+info['shift_ticks'],u,m,h) for t,u,m,h in old]==new
        time=keyaudit.clock(clock)
        off=max(u for t,u,m,h in a if t<cut and h==2)
        gaps=[(time(notes[0][0])-time(off))/(1000*q) for notes in (old,new)]
        assert gaps==info['silence_ms'] and gaps[0]<45<=gaps[1]<57
        rows.append(dict(seed=r['seed'],delay=round(gaps[1]-gaps[0],4),gaps=gaps,
                   prior=len([z for z in a if z[0]<cut and z[3]==2]),left=r['left'],
                   else_identical=len(a)-len(old),moved=len(old)))
    return rows


if __name__=='__main__':
    assert digest(HERE/'confirmed.json')==LOCK and json.loads((HERE/'confirmed.json').read_bytes())==freeze()
    detail=replay_inversions()
    print('positions',len(detail),sum(r['rank_change'] for r in detail),sum(r['sounded'] for r in detail))
    paired={part:pairs(part) for part in ('pilot','controls','fresh')}
    print(paired)
    save(HERE/'readback.json',dict(positions=detail,pairs=paired))
