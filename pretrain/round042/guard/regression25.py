"""R025 steps 25133, explicit hidden vs ordinary R041 and R042 after interruption."""
from pathlib import Path
from unittest.mock import patch
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import proof as f, positive, run
from invalid import reset

BOOK=f.ROOT/'pretrain/round025/returns'
REF=f.LOCAL/'legacy-reference.json'
SOURCE=json.loads((BOOK/'echo_checks.json').read_bytes())['hidden']
CFG=dict(json.loads((BOOK/'echo_results.json').read_bytes())['prompts']['steps'],seed=25133)


def reference():
    seal=f.enter(f.R041)
    p,v=f.request(CFG,None)
    z=dict(f.view(p,v),finish=positive.ending(p),cadential=p['cadential'])
    assert z['midi']==SOURCE['sha256']
    f.LOCAL.mkdir(exist_ok=True,parents=True)
    REF.write_text(json.dumps(f.serial(dict(seal=seal,baseline=z)),sort_keys=True))


def run_case(player):
    seal=f.enter(player)
    import reader,play
    from r029 import join29
    from r025.returns import echo25
    from r024.ledger24 import fingerprint
    from r042 import memory42
    base=json.loads(REF.read_bytes())
    assert base['seal']=='724c04d7e33ef35ab7bddfa85c2849a9fffcba3986fda6ab5f33b573497f9313'
    old=base['baseline']
    assert old['midi']==SOURCE['sha256']
    original=play.perform
    pre,v0,first=run.one(CFG,None,old)
    hidden,h=f.request(dict(CFG,repeat=SOURCE['echo']['request']),None)
    assert reader.performance(hidden)['midi']==old['midi']
    assert hidden['round024']['echo25']['status']=='hidden' and 'memory42' not in hidden['round024']
    assert f.serial(h['assignments'])==old['assignments']
    class Interrupted(Exception):pass
    try:
        with patch.object(echo25,'compare',side_effect=Interrupted):
            reader.chains(**CFG,repeat=dict(event=11,lag=8))
    except Interrupted:pass
    else:raise AssertionError('Missing cancellation')
    reset()
    assert play.perform is original and echo25._active.get() is None
    p,v,r=run.one(CFG,None,old)
    assert not any('echo25' in l for l in p['voicelines'])
    assert r==first and reader.verified42(pre)==reader.verified42(p)
    assert pre['round024']['evidence']==p['round024']['evidence']
    assert f.serial(p['cadential'])==old['cadential']
    assert f.serial(v0['assignments'])==f.serial(v['assignments'])
    extra=positive.compare(p,v,old)
    j=extra['event']
    edge=[round(960*q) for m,q,*_ in p['bass']]+[round(960*p['length'])]
    assert j<old['finish']==positive.ending(p)
    rows=old['assignments'],v['assignments']
    def snap(xs,fn):return sorted(fingerprint(x) for x in xs if fn(x))
    def keep(fn):
        a,b=[snap(xs,fn) for xs in rows]
        assert a==b
        return len(a)
    def altered(i,fn,by):
        a,b=[sorted(by(x) for x in xs if fn(i,x)) for xs in rows]
        return a!=b
    def attacks(i,x):return edge[i]<=x['tick']<edge[i+1]
    def sounding(i,x):return edge[i]<x['end'] and x['tick']<edge[i+1]
    def changes(by):return [i for i in range(len(p['bass'])) if altered(i,attacks,by)]
    held=sorted(join29.sevenths(p,None))
    blocked=set(old['guard'])|set(range(old['finish'],len(p['bass'])))
    for idx in held:
        k=p['structure'][idx]['event']
        blocked.update((k,k+1))
    assert memory42.protected(p)==blocked and not blocked.intersection([j-1,j,j+1])
    details=dict(earlier=keep(lambda x:x['tick']<edge[j]),
                 earlier_crossing=keep(lambda x:x['tick']<edge[j]<x['end']),
                 lower=keep(lambda x:x['track']!=2),
                 protected=keep(lambda x:any(sounding(i,x) for i in blocked)),
                 protected_events=sorted(blocked),seventh_slots=held,
                 changed_note_events=changes(f.note),changed_assignment_events=changes(fingerprint),
                 changed_pitch_events=changes(lambda x:x['pitch']))
    changed={}
    for i in sorted(set(details['changed_assignment_events'])-{j}):
        def ordered(xs):
            return sorted((x for x in xs if attacks(i,x)),key=lambda x:(x['tick'],x['pitch'],x['track']))
        a,b=map(ordered,rows)
        assert [(x['pitch'],x['track']) for x in a]==[(x['pitch'],x['track']) for x in b]
        def diff(field):return [y[field]-x[field] for x,y in zip(a,b) if x[field]!=y[field]]
        def fixed(x):return fingerprint({k:v for k,v in x.items() if k not in ('tick','end')})
        changed[i]=dict(onset_ticks=diff('tick'),release_ticks=diff('end'),
                        finger_changes=len(diff('finger')),same_pitch_order=True,
                        same_non_time_records=list(map(fixed,a))==list(map(fixed,b)))
    details['later']=changed
    result=dict(seal=seal,script=f.sha(Path(__file__).read_bytes()),reference=f.sha(REF.read_bytes()),
                hidden=old['midi'],seed=CFG['seed'],ordinary=r,checks=extra,details=details,
                hidden_assignments_matched=True,repeated_after_interruption=True)
    (f.HERE/(seal[:12]+'-legacy.json')).write_text(json.dumps(result,indent=1)+'\n')
    print(json.dumps(result,indent=1))


if __name__=='__main__':
    if sys.argv[1]=='reference':reference()
    else:run_case(sys.argv[1])
