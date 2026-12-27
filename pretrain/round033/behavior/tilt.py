"""Experimental sensitivity in one process only. No settings or files change in the reader."""
from contextlib import contextmanager
from pathlib import Path
import sys
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import stock


@contextmanager
def direction(arm,wide):
    import numpy as np
    import voice14,priority_runtime,priority
    from r025.returns import echo25
    from r025 import bar25
    import marginal

    core=voice14.Player.decide14
    def tested(player,i,head,base,features):
        if head!=1 or len(base)!=3:
            return core(player,i,head,base,features)
        e=player.env
        row=player.log[-1]
        open_bar=bool(player.pool20 and bar25.free(player,i))
        around=e.sl[max(0,i-1):i+2]
        close=any(getattr(s,'approach',None) or getattr(s,'arrival',None) for s in around)
        other=any(getattr(s,'sixth19',None) or getattr(s,'hemi',0) for s in around)
        strict=open_bar and echo25._free(player,i) and not close and not other
        allowed=open_bar if wide else strict
        pos=priority.position(priority_runtime.signature(e),e.sl[i].beat)
        # Deliberately arbitrary. Emphasize the first pulse vs later ones.
        sign=(1 if pos['pulse']==0 else -1)
        delta=float(arm*sign) if allowed else 0.
        logits=np.asarray(base)+np.asarray(features)@player.weights14
        adjusted=marginal.tilted(base,delta)
        ans=core(player,i,head,adjusted,features)
        noise=np.random.default_rng([player.random14,i,14001]).gumbel(size=3)
        def sample(x):
            return int(np.argmax(noise+x))
        original=sample(logits)
        changed=sample(marginal.tilted(logits,delta))
        assert changed==ans[0]
        row['diag33']=dict(allow=allowed,sign=sign,delta=delta,z=logits.tolist(),
                           original=original,k=changed)
        if wide:
            row['diag33'].update(strict=strict,close=close,other=other,
                holding=any(n['u']>player.a for n in player.held),
                committed=bool(player.due or player.pending or e.enter[i] or e.carry[i] or e.leave[i]))
        return ans
    with patch.object(voice14.Player,'decide14',tested):
        yield
    assert voice14.Player.decide14 is core


def main(wide):
    pin=stock.start()
    before=stock.load()
    print(pin,flush=True)
    with (stock.OUT/('wide.jsonl' if wide else 'tilt.jsonl')).open('w') as f:
        for meter in stock.PAIRS:
            for seed in stock.SEEDS:
                cfg=stock.config('quarter',meter,seed)
                expected=before[stock.serial(cfg)]
                for arm in (0,1,-1):
                    with direction(arm,wide):
                        row=stock.run(cfg)
                    if arm==0:
                        assert row.get('decline')==expected.get('decline')
                        if 'decline' not in row:
                            for k in ('midi','notes','tempo','assignment','allocation','omission'):
                                assert row[k]==expected[k],(cfg,k)
                    print(stock.serial(dict(arm=arm,row=row)),file=f,flush=True)
                print(meter,seed,flush=True)


if __name__=='__main__':
    assert sys.argv[1:] in ([],['--wide'])
    main(bool(sys.argv[1:]))
