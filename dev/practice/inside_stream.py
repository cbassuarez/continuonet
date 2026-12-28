"""Verify the signed keyboard and viol continuation across an interior bow change."""
from contextlib import nullcontext
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from bow_windows import CASES
from passage_audit import LOCAL, load


def run(api, cfg, enabled):
    ir=api['inside_return']
    def original(group, info, hand, **_):
        return group, info, hand
    with nullcontext() if enabled else patch.object(ir,'refine',original):
        result=json.loads(api['realize'](json.dumps(cfg)))
    assert 'error' not in result, result.get('error')
    assert result['seed']==cfg['seed']
    return result


def compare(api, case, seed):
    text,meter,bpm,*_=CASES[case]
    base=dict(text=text,meter=meter,bpm=bpm,style='air',key='C',instrument='viol',
              school='diruta',timing='micro',closing='italian',passes=1,tries=4,
              seed=seed,florid=1,silent=[])
    previous=None
    rows=[]
    for turn in range(3):
        closed=turn==2
        c=dict(base,continuation=dict(keep=None if closed else 3,after=previous))
        if not closed:
            c['finish']=text.partition('|')[0].strip()
        old=run(api,c,False)
        current=run(api,c,True)
        assert old['join29']==current['join29']
        join=current['join29']
        assert join['before']==(previous and previous['digest'])
        assert join['after']['body']['closed']==closed
        assert join['after']['digest']==api['string_player'].fingerprint(join['after']['body'])
        assert 0<=join['pause_ms']<=80
        if not closed:
            assert join['after']['body']['stringHand']['kind']=='viol'
        previous=join['after']
        assert old['trace']['proposalSHA256']==current['trace']['proposalSHA256']
        assert old['bass']==current['bass']
        assert old['length']==current['length']
        grips=current['trace']['grips']
        assert old['trace']['grips']==[{k:v for k,v in g.items() if k!='interior'} for g in grips]
        assert [g['event'] for g in grips]==[0,1,2]
        interior=grips[0].get('interior')
        assert bool(interior)==(seed==96144)
        assert not any('interior' in g for g in grips[1:])
        assert bool(interior)==(old['sha256']!=current['sha256'])
        if not closed:
            assert all(n[1]<current['bass'][3] for n in current['notes'])
        def stable(r):
            return [n for n in r['notes'] if n[0]==48 or n[1]>=r['bass'][1]]
        assert stable(old)==stable(current)
        rows.append(dict(turn=turn,seed=seed,case=case,interior=interior,
                         pause=join['pause_ms'],digest=previous['digest'],closed=closed))
    return rows


if __name__=='__main__':
    assert __debug__
    api,meta=load(None)
    rows=[r for case in CASES for seed in (96131,96144) for r in compare(api,case,seed)]
    for r in rows:
        print(r['case'],r['seed'],r['turn'],bool(r['interior']),r['pause'],r['digest'][:10])
    (LOCAL/'inside'/'continuations.json').write_text(json.dumps(dict(**meta,rows=rows),indent=1)+'\n')
