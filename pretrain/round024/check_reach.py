"""Check the old failures against the actual source MIDI, including each pinned finger."""
from copy import deepcopy
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from check_compound import LINES,SHORT
from check_arrival import confirm


def config(case,short):
    key,seed,q,inst=case[:4]
    if short:
        bpm,school,meter,body=106,'diruta','2/4',SHORT[key]
    else:
        bpm,school,meter,body=92,'couperin' if seed%4<2 else 'continuo','6/8',LINES[key]
    assert not seed%2 and (not short or seed==25636)
    third='853' if q=='v' else '85n3' if key in ('Cm','Fm') else '85#3'
    return dict(key=key,seed=seed,instrument=inst,bpm=bpm,meter=meter,school=school,
                timing='micro',florid=1,text=body+third+('*2' if short else '*3'))


def main(player):
    os.chdir(player)
    sys.path.insert(0,str(player))
    import reader,voice15,keybed,keyaudit,legacy06,substitution15
    from r024 import arrival24
    checked=[]
    test=json.loads((HERE/'short.json').read_bytes())
    assert test['model']==player.name
    dev=json.loads((HERE/'compound_before_reach.json').read_bytes())
    assert (len(dev['failures']),len(test['failures']))==(9,7)
    orig=arrival24.verify
    def state():
        return keybed.Bed.commit,voice15.Player.finger,voice15.Player.prepare
    initial=state()
    for short,rows in [(False,dev),(True,test)]:
        for case in rows['failures']:
            cfg=config(case,short)
            proposals=[]
            def probe(source,proposal,target):
                proposals.append((deepcopy(source),proposal,target))
                return orig(source,proposal,target)
            with patch.object(arrival24,'verify',probe):
                actual=reader.chains(**cfg)
            assert state()==initial
            source,last,t=proposals[-1]
            record=actual['round024']['arrival24']
            assert source['round022']['sha256']==record['source']
            assert record['faults']==case[4]
            before,clock,ppq=keyaudit.decode(legacy06.encode(source))
            after,tempo,resolution=keyaudit.decode(reader.verified24(actual))
            assert (tempo,resolution)==(clock,ppq)
            left=lambda notes:[n for n in notes if n[-1]!=2]
            assert left(before)==left(after)
            def prefix(p):
                return sorted((n['tick'],min(n['end'],t['start']),n['pitch'],n['track'],
                               n['finger'],n.get('transfer')) for n in p['fingering']['assignments']
                              if n['tick']<t['start'] or n['hand']=='L')
            assert prefix(source)==prefix(actual)
            assert substitution15.verify(after,tempo,ppq,actual['fingering']['assignments'])
            faults=confirm(actual,case[2])
            if short:
                assert record['refusals'][-1]['reach'] and record['declined']=='Earlier fingers required'
                assert faults==['held seventh'] and before==after
                assert actual['fingering']==source['fingering']
            else:
                assert record['reach'] and not record['suppressed'] and not faults and before!=after
                assert last is actual
            checked.append(dict(case=case[:4],prefix=len(prefix(actual)),original=record['source'],
                                result=actual['round024']['sha256'],faults=faults))
    # Cancel a proposal while both temporary hooks are installed.
    class Cancel(Exception):
        pass
    commit=keybed.Bed.commit
    def stop(*args,**kw):
        if voice15.Player.finger!=initial[1]:
            raise Cancel
        return commit(*args,**kw)
    with patch.object(keybed.Bed,'commit',stop):
        try:
            reader.chains(**cfg)
        except Cancel:
            pass
        else:
            raise AssertionError('No final proposal')
        assert keybed.Bed.commit is stop
    assert state()==initial
    assert reader.chains(**cfg)['round024']['sha256']==checked[-1]['result']
    (HERE/'reach.json').write_text(json.dumps(dict(model=player.name,interruption='restored',
                                   cases=checked),indent=2)+'\n')
    print('audited',len(checked),'including',sum(bool(r['faults']) for r in checked),'refused changes')


if __name__=='__main__':
    main(Path(sys.argv[1]).resolve())
