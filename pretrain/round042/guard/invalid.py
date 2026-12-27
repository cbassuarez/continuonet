"""Single-call continuation contract tests. Use generated, mutable copies only."""
from pathlib import Path
from copy import deepcopy
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import proof as f


def reset():
    from r030 import measured30
    from r031 import commit31
    from r036 import prepare36
    from r038 import answer38
    from r040 import return40
    from r042 import memory42
    assert measured30._active.get() is None and commit31._window.get()==(None,None)
    assert prepare36._stream.get() is False and answer38._RESTORE.get() is None
    assert return40._gesture.get() is None and memory42._active.get() is None


def check():
    import reader
    from r024.ledger24 import fingerprint
    cfg=dict(f.cases())['chain8-plain']
    token=None
    for c in cfg[:-1]:
        p,v=f.request(c,token)
        token=v['trace']['after']
    target=cfg[-1]
    def final(t,**edits):
        reset()
        try:q,x=f.request(dict(target,continuation=dict(target['continuation'],**edits)),t)
        finally:reset()
        trace=q['round024']
        return dict(midi=trace['sha256'],evidence=trace['evidence'],offers=trace.get('memory42',{}).get('offers',[]))
    before=final(token)
    assert len(before['offers'])==1
    errors=[]
    table={}
    def attempt(label,u,**edits):
        try:info=final(u,**edits)
        except ValueError as exc:
            table[label]=dict(rejected=True,reason=str(exc)[:140])
        except Exception as exc:
            table[label]=dict(rejected=True,other_error=type(exc).__name__,reason=str(exc)[:140])
            errors.append(label)
        else:
            table[label]=dict(rejected=False,offers=info['offers'],same=info['midi']==before['midi'])
            errors.append(label)
    for value in ('1',[],0,True,-1,20):
        attempt('keep_'+repr(value),token,keep=value)
    for label in ['digest','closed','invalid activity','depth','width','bad instrument','nonfinite log',
                  'invalid meter','invalid spelling type','bool local','duration mismatch','accent mismatch']:
        u=deepcopy(token)
        body=u['body']
        history=body['history30']
        if label=='digest':history[1]['x'][0]*=-1
        if label=='closed':body['closed']=True
        if label=='invalid activity':history[1]['x'][0]=0
        if label=='depth':history.extend(history*2)
        if label=='width':history[1]['written'].pop()
        if label=='bad instrument':body['instrument']='other'
        if label=='nonfinite log':history[2]['x'][4]='NaN'
        if label=='invalid meter':history[2]['written'][0]='invalid'
        if label=='invalid spelling type':history[2]['written'][3]=[]
        if label=='bool local':history[1]['written'][1]=True
        if label=='duration mismatch':history[2]['x'][1]=-2.5
        if label=='accent mismatch':history[2]['x'][2]=1-history[2]['x'][2]
        if label!='digest':u['digest']=fingerprint(body)
        attempt(label,u)
    # Missing source is an ordinary unscored return. Finger history is still valid.
    skips={}
    for name in ('barrier','short','other exact spelling'):
        changed=deepcopy(token)
        h=changed['body']['history30']
        if name=='barrier':h[-3]=None
        if name=='short':del h[:3]
        if name=='other exact spelling':h[1]['written'][4]='53'
        changed['digest']=fingerprint(changed['body'])
        try:r=final(changed)
        except ValueError as exc:
            skips[name]=dict(declined=True,why=str(exc)[:100])
        else:
            assert not r['offers'] and r['midi']==before['midi']
            skips[name]=dict(no_offer=True)
    assert before==final(token)
    # Corrupt only a detached copy of the signed offer and inspect public evidence.
    p,v=f.request(target,token)
    bad=deepcopy(p)
    bad['round024']['memory42']['offers'][0]['delta']+=.01
    try:reader.verified42(bad)
    except ValueError:pass
    else:raise AssertionError('corrupted log accepted')
    assert reader.verified42(p)
    reset()
    return dict(source=before,controls=table,skips=skips,failed=errors,repeat=True,tamper=True)


if __name__=='__main__':
    seal=f.enter(sys.argv[1])
    results=dict(seal=seal,script=f.sha(Path(__file__).read_bytes()),**check())
    (f.HERE/(seal[:12]+'-invalid.json')).write_text(json.dumps(results,indent=1)+'\n')
    print('failures',results['failed'])
    assert not results['failed']
