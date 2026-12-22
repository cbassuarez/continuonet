"""Replay the six frozen MR09 exercises in a private process. Never alter the reference."""
import json,sys,traceback
from contextlib import contextmanager
from pathlib import Path
import clausula_live as parent
from division_player import apply
from schulenberg_free import read,save,digest,validate,assess10,keyaudit,record

OUT=parent.LIVE.parents[1]/'micro-10'
LIVE=OUT/'live'


@contextmanager
def installed():
    with parent.installed(),parent.t.connected():
        host=parent.c
        old=host.offer
        model=read(OUT/'clock.json')
        def offer(p,i,*args):
            return apply(p,i,old(p,i,*args),model=model,feasible=host.grips04.feasible)
        try:
            host.offer=offer
            yield
        finally:host.offer=old


def check(uid,p,old,proof,prior):
    data=assess10.encode(p)
    validate(uid,p,data,proof)
    ns,tm,q=keyaudit.decode(data)
    before,et,eq=keyaudit.decode(prior)
    assert eq==q==960
    assert not proof['alerts']
    protected={a[k] for a in old['cadence_pairs'] for k in ('approach','arrival')}
    protected|={r['slot'] for r in old['voicelines'] if 'close07' in r}
    proof['protected']=sorted(protected)
    proof['same_tempo']=tm==et
    proof['same_pitches']=[(n['m'],n['hand']) for n in p['actions']]==[(n['m'],n['hand']) for n in old['actions']]
    by={(a,m):b for a,b,m,h in ns if h==2}
    joins=[];changed=set()
    _,sec=record.clock(p)
    for j,r in enumerate(p['voicelines']):
        g=r.get('division10')
        if not g:continue
        assert j==g['slot'] and j not in protected
        assert all((t,m) in by for t,m in zip(g['played'],g['keys'],strict=True))
        assert g['prior'][0]==g['played'][0] and g['prior'][-1]==g['played'][-1]
        shifts=[1000*(sec(u/q)-sec(v/q)) for u,v in zip(g['played'],g['prior'])]
        joins.append(dict(**g,seconds=sec(g['played'][0]/q)+.13,max_ms=max(map(abs,shifts))))
        changed.add(j)
    proof['runs']=joins
    proof['changed']=prior!=data
    proof['elsewhere']=[j for j in range(len(p['structure'])) if j not in changed and
        [n for n in p['actions'] if n['i']==j]!=[n for n in old['actions'] if n['i']==j]]
    proof['cadences_equal']=not (set(proof['elsewhere'])&protected)
    if not changed:assert data==prior
    else:
        t=joins[0]['played'][0]
        assert [n for n in before if n[0]<t]==[n for n in ns if n[0]<t]
        assert data!=prior
    proof['midi']=digest(data)
    assert proof['cadences_equal'] and proof['same_tempo']
    return data


def main():
    report={}
    for uid in ['36','44','45','312','51c','38']:
        src=parent.LIVE/uid
        cfg=read(src/'checks.json')
        old=read(src/'performance.json')
        prior=(src/'piece.mid').read_bytes()
        dst=LIVE/uid;dst.mkdir(parents=True,exist_ok=True)
        proof=dict(passed=False,reference=digest(prior),model=digest((OUT/'clock.json').read_bytes()))
        try:
            with installed():p=parent.c.perform(cfg['config'],**cfg['settings'])
            save(dst/'performance.json',p)
            d=check(uid,p,old,proof,prior)
            (dst/'piece.mid').write_bytes(d)
            with parent.installed(),parent.t.connected():
                assert assess10.encode(parent.c.perform(cfg['config'],**cfg['settings']))==prior
            proof.update(passed=True,replayed=True)
        except Exception:proof['error']=traceback.format_exc()
        save(dst/'checks.json',proof)
        report[uid]={k:proof.get(k) for k in ('passed','changed','cadences_equal','same_tempo','elsewhere','runs','error')}
        print(uid,proof['passed'],[v['slot'] for v in proof.get('runs',[])],proof.get('elsewhere'),proof.get('error','')[-520:],flush=True)
    save(LIVE/'summary.json',report)


if __name__=='__main__':main()
