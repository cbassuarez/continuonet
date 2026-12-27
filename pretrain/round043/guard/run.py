"""Compare selected commitments and complete reservations with the pinned R042 evidence."""
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
import json,sys,traceback
sys.path.insert(0,str(Path(__file__).resolve().parent))
import check as c


def reset():
    from r030 import measured30
    from r031 import commit31
    from r036 import prepare36
    from r038 import answer38
    from r040 import return40
    from r042 import memory42
    from r043 import rehearse43
    from r024.recall import recall24
    from r025.returns import echo25
    from r025.opening import execute25
    from r025 import bar25
    from r033 import music33
    assert measured30._active.get() is None and commit31._window.get()==(None,None)
    assert prepare36._stream.get() is False and answer38._RESTORE.get() is None
    assert return40._gesture.get() is None and memory42._active.get() is None
    assert rehearse43.fresh() is False and recall24._active.get() is None and echo25._active.get() is None
    assert execute25._active.get() is None and music33._current.get() is None and bar25._current.get() is None


def hooks():
    import voice11,voice15,keybed,play,grips04
    return (voice11.Player.prepare,voice15.Player.prepare,voice15.Player.finger,keybed.Bed.commit,
            play.perform,grips04.choose)


def verify(p,v):
    import reader
    tr=p['round024']
    log=tr.get('rehearsal43')
    assert tr['model']=='R043'
    assert reader.verified43(p)
    checks={}
    for i,s in enumerate(p['structure'][:-1]):
        if set(s['degrees'])!={7,6,3}:continue
        a=p['structure'][i+1]
        if set(a['degrees'])!={8,5,3} or s['b']-a['b']!=1:continue
        at=round(960*a['t'])+round(960*a['d'])//5
        heard={(m-a['b'])%12 for t,u,m,h in v['notes'] if t<=at<u and h==2}
        third=(a['degrees'][3]-a['b'])%12
        checks[str(i)]=dict(correct=third in heard and (7-third) not in heard,
                            fifth=7 in heard,full=all((m-a['b'])%12 in heard for m in a['voicing']))
    if log:
        q=deepcopy(p)
        q['round024']['rehearsal43']['mode']='changed'
        try:reader.verified43(q)
        except ValueError:pass
        else:raise AssertionError('Changed rehearsal was accepted')
        assert reader.verified43(p)
    return dict(rehearsal=log,entry=checks)


def exercise(name,cfg):
    from r043 import rehearse43
    original=c.proof.request
    native=rehearse43.fresh
    active=[]
    logs=[]
    def observe():
        actual=native()
        active.append(actual)
        return actual
    def request(opts,token):
        reset()
        before=hooks()
        with patch.object(rehearse43,'fresh',observe):
            try:p,v=original(opts,token)
            finally:
                assert before==hooks()
        reset()
        logs.append(verify(p,v))
        return p,v
    with patch.object(c.proof,'request',request):row=c.chain(name,cfg)
    reset()
    return row,logs,active


def initial():
    base=c.load(c.REFERENCE)
    assert base['seal']=='9dbbd899f0ff193633ff8dbf000e1f6b631e9c3e11c460e1bfcd568ec7f43060'
    assert base['script']==c.sha(Path(c.__file__).read_bytes())
    return base['rows']


def compare(name,history,cur,logs,active):
    old=history[name]
    eligible=name.startswith(('fault-','empty-','prior-')) or name in ('option-omitted','return-r042-steps')
    assert active and all(bool(x)==eligible for x in active),active
    assert len(cur)==len(old)
    def diff(x,y):return sorted(k for k in x.keys()|y.keys() if x.get(k)!=y.get(k))
    summary=dict(jobs=len(cur),declined='declined' in cur[-1],fresh=eligible,
                 changed=[diff(x,y) for x,y in zip(old,cur,strict=True)],
                 carried=sum(x.get('resolved',0) for x in cur),held=sum(x.get('retained',0) for x in cur),
                 pauses=[x['pause'] for x in cur if x.get('pause')],midi=cur[-1].get('midi'))
    if not name.startswith(('fault-','empty-')) and name!='option-omitted':
        assert all(not x['rehearsal'] for x in logs)
        assert old==cur,summary['changed']
        if summary['declined']:summary['reason']=cur[-1]['reason']
        return summary
    v=cur[0]
    assert not summary['declined']
    if name=='option-omitted':
        assert 1 in v['omit']
        if not logs[0]['rehearsal']:
            assert old==cur
            return summary
        source=old[0]
    else:source=history['fault-'+name.split('-')[1]][0]
    log=logs[0]['rehearsal']
    assert log and log['mode']!='unresolved'
    assert log['reference']==source['midi'] and log['slots']==source['required']==v['required']
    assert not v['failures'] and all(x['ok'] for x in v['actual'].values())
    assert len(v['actual'])==len(v['required'])==2
    assert all(x['correct'] for x in logs[0]['entry'].values())
    for k in ['score','registration','style']:assert v[k]==source[k],k
    for k,field in [('lower','lower'),('clock','tempo')]:
        assert log[k]==(v[field]==source[field])
        if log['pinned']:assert log[k]
    summary.update(mode=log['mode'],pinned=log['pinned'],clock=log['clock'],lower=log['lower'],
                   pitch_class_entry=logs[0]['entry'],slots=v['required'],omitted=v['omit'],
                   held_ranks=[r['held'][0] for r in v['actual'].values()])
    return summary


def main(player,scope='all'):
    seal=c.enter(player)
    history=initial()
    archive=c.LOCAL/(seal[:12]+'-'+scope+'.json')
    names=list(c.cases())
    found={}
    results={}
    errors={}
    if scope=='controls':names=[v for v in names if not v[0].startswith(('fault-','empty-'))]
    elif scope=='faults':names=[v for v in names if v[0].startswith(('fault-','empty-'))]
    else:assert scope=='all'
    names.sort(key=lambda v:(v[0].startswith(('fault-','empty-')),v[0].startswith('option-')))
    for title,cfg in names:
        try:
            rows,logs,active=exercise(title,cfg)
            found[title]=dict(rows=rows,logs=logs,active=active)
            results[title]=compare(title,history,rows,logs,active)
            print(title,results[title].get('mode','same'),flush=True)
        except Exception:
            errors[title]=traceback.format_exc()
            print(title,errors[title],flush=True)
        archive.write_text(json.dumps(dict(results=found,errors=errors),indent=1)+'\n')
    pairs=0
    for i in c.FAULTS:
        a,b='fault-'+str(i),'empty-'+str(i)
        if a not in results or b not in results:continue
        x,y=[found[k]['rows'][0] for k in (a,b)]
        different=[k for k in x if x[k]!=y[k] and k not in ('physical','join','mode','pause','retained','token')]
        if different:errors[a+' vs empty']=different
        else:pairs+=1
    summary=dict(seal=seal,reference=c.sha(c.REFERENCE.read_bytes()),capture=c.sha(archive.read_bytes()),
        script=c.sha(Path(__file__).read_bytes()),jobs=sum(r['jobs'] for r in results.values()),
        exact=sum(r['jobs'] for r in results.values() if not any(r['changed'])),
        paired=pairs,errors=errors,results=results)
    (c.HERE/(seal[:12]+'-'+scope+'.json')).write_text(json.dumps(summary,indent=1)+'\n')
    print(summary['jobs'],summary['exact'],pairs,list(errors))
    assert not errors


if __name__=='__main__':main(*sys.argv[1:])
