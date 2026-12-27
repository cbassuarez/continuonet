"""Admit one explicit upper-hand stroke on the ordinary, still uncommitted reading."""
from r024 import ledger24
from r029 import join29
from r030 import measured30
from r031 import commit31
from r042 import memory42

require=join29.require


def region(rows,start,end,origin=0):
    """Keep the entire bass and incoming holds in the fixed set, transfers included."""
    fixed,grip,heard=[],[],[]
    for row in rows:
        n=join29.contact29._shift(row,-origin)
        key=ledger24.canonical(n)
        if start<=n['tick']<end and n['track']!=0:
            grip.append(key)
        else:
            fixed.append(key)
        if n['tick']<end and start<n['end']:
            heard.append(key)
    return sorted(fixed),sorted(grip),sorted(heard)


def certify(p,q,request,projection):
    trace=q['round024']
    change=trace['strokes24']['change']
    s=q['structure'][change['slot']]
    start,end=change['cut'],round(960*(s['t']+s['d']))
    old=region(p['fingering']['assignments'],start,end)
    new=region(q['fingering']['assignments'],start,end)
    require(old[0]==new[0] and old[1]!=new[1],'Stroke changed unrelated fingers')
    state=join29.state_of((request or {}).get('after'))
    result=join29.judge(q,request or {},state,projection)
    after=result['after']['body']
    def emitted(body):
        return region(body['physical']['rows'],start,end,body['starts'][-1])
    played=emitted(after)
    require(played[2]==new[2],'Stroke missing from played hand')
    if request is None:
        require(not result['pause_ms'] and not result['edits'],'Stroke changed the hand')
        return
    prior=p['round024']['join29']
    before=prior['after']['body']
    for k in ('pause_ms','edits','keep','resolved','before'):
        require(prior[k]==result[k],'Stroke changed '+k)
    for k in ('starts','owed','closed','stages','instrument'):
        require(before[k]==after[k],'Stroke changed '+k)
    for k in ('tempo','cut'):
        require(before['physical'][k]==after['physical'][k],'Stroke changed '+k)
    # Posture describes which keys actually sound 120 ms into the last slot.
    # A roll on that slot can change posture, never the written guide or pace.
    require(dict(before['last'],posture=after['last']['posture'])==after['last'],'Changed guide')
    original=emitted(before)
    require(original[0]==played[0] and original[2]==old[2],'Projection changed the hand')
    trace['join29']=dict(prior,**result)
    measured30.commit(q,measured30.checked(state))
    trace['evidence']=ledger24.evidence(q)


def offer(p,choice,request,projection):
    from r024.strokes import strokes24
    blocked=memory42.protected(p)
    log=p['round024'].get('memory42',{})
    if log.get('status')=='accepted':
        # An explicit stroke follows the draw. Never erase its cause or the answer.
        blocked.update(range(log['event']+1))
    def allowed(j):
        if commit31.preview(j):
            raise strokes24.Decline('lookahead')
        if j in blocked:
            raise strokes24.Decline('reserved cadence, finish or memory')
    def check(q):
        certify(p,q,request,projection)
    return strokes24.guarded(p,allowed,check,**choice)
