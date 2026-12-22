"""Recompute the musical checks from prompts. See check_media.py for audio and disk MIDI."""
import json
from pathlib import Path
from collections import Counter
import decisions,play
from figcheck import check
from play import perform

def inspect(p):
    # A conservative feasibility screen. This does not select a fingering.
    keys={}; prev={}; widest=0
    for n in p['actions']:
        m=n['m'];t=n['on']
        assert n['end']-t>=.015, n
        assert 35<=m<=84 and t+1e-7>=prev.get(m,0),n
        prev[m]=n['end']
        keys={k:v for k,v in keys.items() if v['end']>t+1e-7}
        keys[m]=n
        right=[k for k,v in keys.items() if v['hand']=='R']
        left=[k for k,v in keys.items() if v['hand']=='L']
        for grip in (right,left):
            if grip:
                widest=max(widest,max(grip)-min(grip))
                assert max(grip)-min(grip)<=12 and len(grip)<=5,(grip,n)
        assert not left or not right or min(right)>max(left),(left,right,n)
    # Check actual key releases and landings, as well as skeleton intervals.
    cp=p['counterpoint']
    assert not cp['parallels'] and not cp['unprepared'],cp
    prepared=0
    for a,b,x,y,j in cp['required_motion']:
        assert j is not None
        m=p['structure'][a]['voicing'][j]; dest=p['structure'][b]['voicing'][j]
        t=p['structure'][b]['t']; before=p['structure'][a]['t']
        assert 1<=m-dest<=2
        assert any(e['m']==m and t-.28<=e['end']<=t+.01 for e in p['actions']),(m,t)
        assert any(e['m']==dest and abs(e['on']-t)<.045 for e in p['actions']),(dest,t)
        if a and p['structure'][a-1]['voicing'][j]==m and p['structure'][a]['b']%12==p['structure'][b]['b']%12:
            assert any(e['m']==m and e['on']<before-.02 and e['end']>before+.02 for e in p['actions']),(m,before)
            prepared+=1
    report=check(p['expanded'],p['sig'],p['events'],.01)
    assert not report['misses'],report['misses'][:1]
    assert report['bass']['pitches_and_onsets_match']
    return dict(bass=len(p['bass']),intervals=report['hits'],resolutions=len(cp['required_motion']),
                carried_preparations=prepared,seams=len(cp['cross_cycle']),span=widest)
