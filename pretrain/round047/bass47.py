"""Try an explicit lower return on the ordinary plan before exporting its hand."""
from copy import deepcopy
from functools import wraps
from r024 import ledger24
from r029 import join29
from r030 import measured30
from r031 import commit31
from r043 import rehearse43

require=join29.require


def witness(plain,trial,log,origin=0):
    """One shortened principal and two new notes, with every other contact fixed."""
    event=log['event']
    choice,=(r for r in log['decisions'] if r['event']==event)
    (a,z,m),_,(_,end,_)=choice['notes']
    commit31.check(log,trial,origin)
    def others(rows,changed):
        selected=[]
        for r in rows:
            slot=(r['tick']-origin,r['end']-origin,r['pitch'])
            if changed and r['track']==1 and list(slot) in choice['notes'][1:]:
                continue
            if changed and r['track']==0 and slot==(a,z,m):
                r=dict(r,end=origin+end)
            selected.append(ledger24.canonical(r))
        return sorted(selected)
    require(len(trial)==len(plain)+2 and others(trial,True)==others(plain,False),'Neighbor changed other fingers')


def confirm(base,q,request,projection):
    trace=q['round024']
    log=trace['pince']
    witness(base['fingering']['assignments'],q['fingering']['assignments'],log)
    state=join29.state_of((request or {}).get('after'))
    result=join29.judge(q,request or {},state,projection)
    if request is None:
        require(not result['pause_ms'] and not result['edits'],'Turn changed the hand')
        return
    old=base['round024']['join29']
    for k in ('pause_ms','edits','keep','resolved','before'):
        require(old[k]==result[k],'Turn changed '+k)
    before=old['after']['body']
    body=result['after']['body']
    for k in ('starts','last','owed','closed','stages','instrument'):
        require(before[k]==body[k],'Turn changed '+k)
    for k in ('tempo','cut'):
        require(before['physical'][k]==body['physical'][k],'Turn changed '+k)
    witness(before['physical']['rows'],body['physical']['rows'],log,body['starts'][-1])
    trace['join29']=dict(old,**result)
    # The measured history observes written bass attacks and upper notes.
    # Only carry the original normalized observations if they remain true.
    require(measured30.remember(q)==measured30.remember(base),'Turn changed observed history')
    body['history30']=deepcopy(before['history30'])
    result['after']['digest']=ledger24.fingerprint(body)


def ordered(lock):
    def decorate(read):
        @wraps(read)
        def call(*args,**kw):
            choice=kw.get('pince')
            if choice is None or not rehearse43.ordinary(dict(kw,pince=None,projection=None)):
                return read(*args,**kw)
            from r024.bank import turn24
            import reader
            request,projection=kw.get('continuation'),kw.get('projection')
            with lock:
                base=read(*args,**dict(kw,pince=None))
                with commit31.window(request,projection):
                    q=turn24.apply(base,**choice)
                log=q['round024']['pince']
                if log['status']=='explicit':
                    try:
                        confirm(base,q,request,projection)
                    except (ValueError,AssertionError) as exc:
                        q=deepcopy(base)
                        log=dict(log,status='declined',reason=str(exc)[:140] or 'Changed the retained hand')
                        log.pop('event',None)
                        log.pop('fingers',None)
                        q['round024']['pince']=log
                q['round024']['evidence']=ledger24.evidence(q)
                reader.verified24(q)
                return q
        return call
    return decorate
