"""Identify complete returning written statements without observing a future note."""
from r025.returns import echo25
from r029.join29 import require

WIDTHS=frozenset(range(5,16))-{8}


def shape(piece):
    """The finish restarts at local zero with the last cycle number."""
    slots=piece['structure']
    starts=[s['event'] for s in slots if not s['part'] and not s['local']]
    n=starts[1] if len(starts)>1 else len(piece['bass'])
    limit=n*len(piece['plans'])
    if n not in WIDTHS or limit>len(piece['bass']):
        return None
    if starts!=list(range(0,limit,n))+([limit] if limit<len(piece['bass']) else []):
        return None
    return n,limit


def boundary(piece,history):
    form=shape(piece)
    keep=piece['round024']['join29']['keep']
    if form and keep:
        n,end=form
        if keep<=end and keep%n==0 and complete(history,n):
            return n


def complete(history,n):
    return len(history)>=n and all(
        r and r['written'][1]==i for i,r in enumerate(history[-n:]))


def incoming(state,prior):
    if state and 'ground51' in state:
        n=state['ground51']
        require(type(n) is int and n in WIDTHS and complete(prior,n),
                'Invalid statement boundary')
        return n


def match(p,prior,seen,event,width):
    from r030 import measured30
    form=shape(p)
    if not form:
        return None
    n,end=form
    if event>=end:
        return None
    start=event-event%n
    if not start and width!=n:
        return None
    # Test the entire previous statement even where the recurrent window
    # starts inside it. Do not inspect what the current suffix will play.
    previous=seen[start-n:start] if start else prior[-n:]
    if not complete(previous,n) or not all(seen[start:event]):
        return None
    meter=echo25._meter(p,p['meter'])
    written=[measured30.signature(s,meter) for s in p['structure']
             if start<=s['event']<start+n]
    if written==[r['written'] for r in previous]:
        return n
