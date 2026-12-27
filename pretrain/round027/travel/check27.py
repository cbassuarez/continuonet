"""No proposal on protected work. Cancellation and forecast-horizon checks."""
import sys
from pathlib import Path
from copy import deepcopy
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
from observe import *
import breath27,wait27
from confirm27 import freeze


def checks(cfg,expected):
    native=binds26.plan
    result={}
    def run(p,packet,respond):
        base=native(p,packet,respond)
        digest=ledger24.fingerprint(base)
        event,slot,cut,schedule,ticks,physical=wait27.inspect(base)
        hooks=keybed.Bed.commit,play.perform
        def blocked(*args):
            assert hooks!=(keybed.Bed.commit,play.perform)
            raise ValueError('Blocked proposal')
        with patch.object(arrival24,'handle',blocked):
            report=[]
            assert wait27.plan(base,packet,respond,report=report) is base
            assert report[0]['reason']=='Blocked proposal'
        assert hooks==(keybed.Bed.commit,play.perform)
        def interrupted(*args):
            assert hooks!=(keybed.Bed.commit,play.perform)
            raise KeyboardInterrupt
        with patch.object(arrival24,'handle',interrupted):
            try:
                wait27.plan(base,packet,respond)
            except KeyboardInterrupt:
                pass
            else:
                raise AssertionError('Interruption suppressed')
        assert hooks==(keybed.Bed.commit,play.perform) and ledger24.fingerprint(base)==digest
        for patch_ in (dict(mode='reference'),dict(details=dict(approaches=[{}])),dict(arrival24={})):
            control=dict(base,round022=dict(base['round022'],**patch_))
            assert wait27.plan(control,packet,respond) is control
        result.update(cancel=True,blocked=True,skipped=3)
        original=breath27.predict(base,event)
        assert original and original['occupied']==expected['forecast']
        fake=deepcopy(base)
        pos=base['bass'][event][1]
        prior_mpb=base['trajectory'][event-1]['mpb']
        horizon=pos-75000/prior_mpb
        fake['actions']=[dict(n,end=min(n['end'],horizon+.00005)) for n in fake['actions'] if n['on']<horizon]
        fake['actions'].append(dict(hand='R',m=86,on=horizon+.005,end=pos+.1,bass=0))
        fake['trajectory']=fake['trajectory'][:event]
        assert breath27.predict(fake,event)==original
        result['hidden']=True
        return base
    with patch.object(binds26,'plan',run):
        p=reader.round026(**cfg)
    assert reader.performance(p)['midi']==expected['original']
    return result


if __name__=='__main__':
    panel=freeze()
    result=json.loads((HERE/'pilot.json').read_bytes())
    values=checks(panel['pilot'][0]['cfg'],result['rows'][0])
    print(values)
    save(HERE/'checks.json',values)
