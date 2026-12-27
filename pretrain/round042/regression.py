"""Unmodified prior suites with a separate check of the one intentional change."""
from pathlib import Path
from unittest.mock import patch
import sys,json
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent))
from round026 import check as suite
from round026.check import prior

def exercise():
    import reader,play
    from r025.returns import echo25
    from r042 import memory42
    cfg=dict(prior.read('returns/echo_results.json')['prompts']['steps'],seed=25133)
    reference=prior.read('returns/echo_checks.json')['hidden']['sha256']
    original=play.perform
    def ordinary():
        assert echo25._active.get() is None and memory42._active.get() is None
        assert play.perform is original
        p=reader.chains(**cfg)
        assert not any('echo25' in v for v in p['voicelines'])
        decision=p['round024']['memory42']
        ledger=reader.performance(p)
        assert decision['reference']==reference and decision['status']=='accepted'
        assert decision['event']==11 and decision['before']==[69]
        assert decision['after']==[69,71,69,71,69,67,69]
        assert ledger['midi']=='42ea6884077d993718c9fca1138dac7a629f55f434d00cf707a7c67bca042837'
        assert not ledger['summary']['physical']['unresolved_exact']
        return dict(sha=ledger['midi'],evidence=p['round024']['evidence'],decision=decision)
    before=ordinary()
    class Cancel(Exception):pass
    try:
        with patch.object(echo25,'compare',side_effect=Cancel):
            reader.chains(**cfg,repeat=dict(event=11,lag=8))
    except Cancel:pass
    else:raise AssertionError('Missing cancellation')
    assert ordinary()==before
    # Explicit studies already disable ordinary recurrence. For the legacy
    # post-cancellation MIDI equality alone, restore zero ordinary contribution.
    with patch.object(memory42,'correction',lambda xs,lag:0.):
        result=returns()
    assert ordinary()==before
    (D/'cancellation.json').write_text(json.dumps(before,indent=1)+'\n')
    return result

if __name__=='__main__':
    returns=prior.returns
    with patch.object(prior,'returns',exercise):
        suite.check(Path(sys.argv[1]).resolve(),D)
