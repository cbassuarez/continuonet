"""The first note of the division has to agree with the travelling hand."""
from contextvars import ContextVar
from contextlib import contextmanager
from r132 import opening132

_active=ContextVar('division133',default=None)

@contextmanager
def request(base,plan,fixed):
    changes={}
    starts=opening132.identify(base)
    for n in base['actions']:
        m=n['m']
        if (m in plan and not n['i'] and n['hand']=='R' and n['kind'].startswith('diminution-')
            and starts.get(m)==round(n['on']*960)):
            changes[m]=starts[m],plan[m]
    prior=[(n['action'],n['mode']) for n in base['trajectory']] if fixed else None
    token=_active.set((changes,prior))
    try:yield
    finally:_active.reset(token)

def begin(env):
    trial=_active.get()
    if trial and trial[1] is not None:
        if len(trial[1])!=len(env.score):raise ValueError('Different event count at return')
        env.events128=trial[1]

def initial(m,a,timing,kb):
    trial=_active.get()
    if not trial or m not in trial[0]:return a,timing
    x,y=trial[0][m]
    if a!=x:return a,timing
    stamps=list(timing['on'])
    stamps[0]=kb.sec(y)
    return y,dict(timing,on=stamps)
