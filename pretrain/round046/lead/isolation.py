"""One exposed request in study, preview and whole forms. Real cancellation in the retry."""
from pathlib import Path
import json,sys
from copy import deepcopy
sys.path.insert(0,str(Path(__file__).resolve().parent))
import probe
from probe import c,HERE,sha


def run(path,tag):
    seed=probe.init(path)
    import reader,voice15
    from r043 import rehearse43
    from r044 import back44
    base=tag=='before'
    if not base:from r046 import lead46
    def clean():
        assert not rehearse43.fresh() and back44._active.get() is None
        if not base:assert not lead46._retry.get()
        assert hook==voice15.Player.prepare
    hook=voice15.Player.prepare
    cfg=c.JOBS[41]['cfg']
    cases=dict(study=dict(study={'mode':'cadence'}),preview=dict(continuation={'keep':4}),
               bypass=dict(anticipate=False))
    result=dict(seal=seed,script=sha(Path(__file__).read_bytes()),references={})
    clean()
    if not base:
        class Interrupted(Exception):pass
        def stop(frame,kind,event):
            if kind=='call' and frame.f_code is lead46._lead.__code__:
                if frame.f_locals['j']+1 in frame.f_locals['targets']:
                    assert rehearse43.fresh() and back44._active.get() and lead46._retry.get()
                    raise Interrupted
        assert sys.getprofile() is None
        try:
            sys.setprofile(stop)
            reader.chains(**cfg)
        except Interrupted:result['cancelled']=True
        else:raise AssertionError('No active retry')
        finally:sys.setprofile(None)
        clean()
    for name,extra in cases.items():
        p=reader.chains(**cfg,**extra)
        v=probe.collect(p)
        assert not p['round024'].get('rehearsal43')
        if name=='preview':
            tr=p['round024']['join29']
            assert tr['keep']==4
            v['after']=tr['after']['digest']
        result['references'][name]={k:v[k] for k in ('midi','hands','after') if k in v}
        clean()
    if not base:
        assert result['references']==probe.read(HERE/'before.json')['references']
        p=reader.chains(**cfg,continuation={})
        v=probe.collect(p)
        assert p['round024']['rehearsal43']['lead46']
        assert not v['failed'] and not v['errors']
        ref=probe.read(HERE/'staged.json')['rows']['41']
        for k in ('midi','hands','binds','marks'):assert json.loads(json.dumps(v[k]))==ref[k],k
        assert p['round024']['join29']['after']['body']['physical']['rows']==p['fingering']['assignments']
        clean()
        result['whole']=v['midi']
        lead46.check(p,p)
        errors={}
        def reject(name,q):
            try:lead46.check(p,q)
            except ValueError as ex:errors[name]=str(ex)
            else:raise AssertionError(name)
        i,k,m=v['binds'][0]
        q=deepcopy(p)
        q['voicelines'][i]['prior']=((k+1)%3,m)
        reject('bind rank',q)
        q=deepcopy(p)
        row=next(x for x in q['fingering']['assignments'] if x['track']==2 and
                 x['pitch']==m and x['tick']==round(960*q['structure'][i]['t']))
        row['tick']+=1
        reject('bind strike',q)
        i,j,_,k,a,b,t=v['marks'][0]
        q=deepcopy(p)
        q['structure'][i]['voicing']=list(q['structure'][i]['voicing'])
        q['structure'][i]['voicing'][k]+=12
        reject('mark rank',q)
        q=deepcopy(p)
        row=next(x for x in q['fingering']['assignments'] if x['track']==2 and x['pitch']==a and x['end']==t)
        row['end']-=1
        reject('mark release',q)
        q=deepcopy(p)
        q['cadential']['cadences']=[]
        reject('mark deleted',q)
        result['rejections']=errors
        clean()
    print(result)
    (HERE/(tag+'.json')).write_text(json.dumps(result,indent=1)+'\n')


if __name__=='__main__':run(*sys.argv[1:])
