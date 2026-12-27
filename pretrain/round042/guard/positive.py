"""Post hoc positive and paired negative controls, separate from the original stress panel."""
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import run,proof as f
from invalid import reset

PANEL=f.HERE.parent/'panel.py'
PIN='50a15e2efd00ef2cdf6bbde3545ed17b26129a484a4f0fde95e0d1fabc885df3'
REF=f.LOCAL/'positive-reference.json'


def tasks():
    assert f.sha(PANEL.read_bytes())==PIN
    sys.path.append(str(PANEL.parent))
    import panel
    yield 'score', [next(c for i,c in panel.cases() if i==4 and c['seed']==420445)]
    book=f.data(next(iter(f.PINS)))['takes']
    for key in ['8-arc-harpsichord-320060','16-rise-harpsichord-320030','8-rise-organ-320085']:
        for mode in ('plain','stroke'):
            title='earlier-'+key+'-'+mode
            chain=deepcopy(book[title]['requests'])
            del chain[-1]['continuation']['recall']
            yield title,chain


def ending(p):
    slots=p['structure']
    starts=[s['event'] for s in slots if s['part']==s['local']==0]
    return starts[len(p['plans'])] if len(starts)>len(p['plans']) else len(p['bass'])


def reference():
    result={}
    for title,jobs in tasks():
        token=None
        rows=[]
        for cfg in jobs:
            p,v=f.request(cfg,token)
            token=v['trace']['after'] if v['trace'] else None
            rows.append(dict(f.view(p,v),finish=ending(p)))
        result[title]=rows
        print('base',title,rows[-1]['midi'][:12],flush=True)
    return result


def compare(p,v,old):
    import reader
    log=p['round024'].get('memory42',{})
    if log.get('status')!='accepted':return {}
    n=log['event']
    start=round(p['bass'][n][1]*960)
    stop=round(p['bass'][n+1][1]*960)
    def piece(view):
        return [m for t,u,m,h in view['notes'] if h==2 and start<=t<stop]
    a,b=piece(old),piece(v)
    assert a!=b
    i=ending(p)
    assert old['finish']==i and n<i
    ext={}
    if i<len(p['bass']):
        edge=round(p['bass'][i][1]*960)
        def section(view):
            return f.serial([r for r in view['assignments'] if r['end']>edge])
        assert section(old)==section(v)
        ext['finish_contacts']=len(section(v))
    q=deepcopy(p)
    q['round024']['memory42']['event']+=1
    try:reader.verified42(q)
    except ValueError:pass
    else:raise AssertionError('event mutation accepted')
    return dict(event=n,lag=log['lag'],before=len(a),after=len(b),
                sequence_changed=True,activity=log.get('activity'),**ext)


def candidate(seal):
    import reader
    from r042 import memory42
    base=json.loads(REF.read_bytes())
    assert base['seal']=='724c04d7e33ef35ab7bddfa85c2849a9fffcba3986fda6ab5f33b573497f9313'
    completed={}
    controls={}
    for title,jobs in tasks():
        token=None
        refs=base['rows'][title]
        for i,(cfg,old) in enumerate(zip(jobs,refs,strict=True)):
            p,v,r=run.one(cfg,token,old)
            if i<len(jobs)-1:
                assert r['status']!='accepted'
                token=v['trace']['after']
        extra=compare(p,v,old)
        controls[title]=(cfg,token,old,p,r)
        completed[title]=dict(**r,**extra)
        print(title,r['status'],extra,flush=True)
    positive=[k for k,r in completed.items() if r['status']=='accepted']
    if positive:
        picked=positive[0]
        cfg,token,old,original,_=controls[picked]
        seen=[]
        native=memory42.compare
        def refused(*args,**kw):
            seen.append(True)
            raise ValueError('guard replay decline')
        with patch.object(memory42,'compare',refused):
            q,v,r=run.one(cfg,token,old)
            assert r['status']=='declined' and r['midi']==old['midi'] and seen
        assert memory42.compare is native
        reset()
    else:picked=None
    # Keep both source cases available, and interleave the same target with different histories.
    repeat=[]
    for title,(cfg,token,old,original,outcome) in reversed(list(controls.items())):
        p,v,r=run.one(cfg,token,old)
        assert r==outcome and reader.verified42(original)==reader.verified42(p)
        assert p['round024']['evidence']==original['round024']['evidence']
        repeat.append(title)
    report=dict(seal=seal,reference=f.sha(REF.read_bytes()),panel=PIN,
                script=f.sha(Path(__file__).read_bytes()),accepted=positive,
                refused_replay=picked,repeated=repeat,rows=completed)
    (f.HERE/(seal[:12]+'-positive.json')).write_text(json.dumps(report,indent=1)+'\n')


if __name__=='__main__':
    if sys.argv[1]=='reference':
        seal=f.enter(f.R041)
        f.LOCAL.mkdir(exist_ok=True,parents=True)
        REF.write_text(json.dumps(f.serial(dict(seal=seal,rows=reference())),sort_keys=True))
    else:candidate(f.enter(sys.argv[1]))
