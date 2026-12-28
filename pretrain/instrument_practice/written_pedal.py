"""Let open stretches around written changes answer the player's setting."""
from contextlib import contextmanager
from unittest.mock import patch

import keybed
import pedal


@contextmanager
def policy(amount):
    if not 0<amount<=1:
        yield
        return
    support=pedal.support

    @contextmanager
    def spacing(c):
        original=keybed.Bed.commit
        with support(c) as occupied:
            if not occupied or c.get('instrument','harpsichord')!='harpsichord':
                yield occupied
                return
            # The practice planner requests light playing over a pedal with
            # written dissonances. Retain it on all figures and short steps.
            # Caller-specified masks bypass this entire study at the bridge.
            head=pedal.opening(c)
            open_slots={i for i,s in enumerate(head) if i in occupied and
                        s.text=='_' and s.d>=3 and not s.part}
            prepare=keybed.Bed.commit

            def place(kb,events,i,end):
                # The older fallback shortens one key to permit a fresh attack
                # on the next bass. A grip already renewing inside this span
                # needs no extra breath on the barline. Use exactly the same
                # decision for the finger solver's trial bed and the real bed.
                if i in open_slots and getattr(kb.right,'speaking',None):
                    keys=[m for a,b,m,h,k,_ in events if h=='R']
                    if len(keys)>len(set(keys)):
                        return original(kb,events,i,end)
                return prepare(kb,events,i,end)

            with patch.object(keybed.Bed,'commit',place):
                yield occupied-open_slots

    with patch.object(pedal,'support',spacing):
        yield
