"""Reopen only the incomplete trials with one additional native projection."""
from contextlib import contextmanager
from hashlib import sha256
from collections import Counter
from pathlib import Path
from unittest.mock import patch
import json,sys,os
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from overlap import ROOT,FROZEN,refs,longest
player=Path(sys.argv[1]).resolve()
os.chdir(player)
sys.path.insert(0,str(player))
import reader,keybed,keyaudit,voice15,legacy06
from r028 import ground28 as g
from r025.anticipate import anticipate25


@contextmanager
def earlier(base,required):
    rank=min(required)
    cut=round(base['structure'][rank]['t']*960)
    old=g.commitments(base,cut)
    with g.schedule(base,required):
        commit=keybed.Bed.commit
        extend=keybed.Bed.extend
        finger=voice15.Player.finger
        def entry(bed,events,i,end):
            def release(t,u,k,h):
                n=old.get((t,2,k)) if h=='R' else None
                if not n or n['end']>end or n['end']<=t:
                    return u
                return n['end']
            return commit(bed,[(t,release(t,u,k,h),k,h,s,v) for t,u,k,h,s,v in events],i,end)

        def bound(bed,k,t,u):
            n=old.get((bed.keys[k]['a'],2,k))
            if n and t<n['end']<=u:
                u=n['end']
            return extend(bed,k,t,u)

        def supports(r,i):
            if i!=rank:
                return finger(r,i)
            extra=anticipate25.orders(r,i,{(a,k):n['end'] for (a,h,k),n in old.items() if h==2})
            with patch.object(r,'order15',r.order15|extra):
                return finger(r,i)
        with patch.object(keybed.Bed,'commit',entry),patch.object(keybed.Bed,'extend',bound),patch.object(voice15.Player,'finger',supports):
            yield


def additional(base,packet,respond):
    trace=base['round022']
    cfg=packet['config']
    seen=g.written(base,{})
    rows=g.policy.inspect(base,{r['event']:r['degree'] for r in seen.values()})
    first=next(r for r in rows if r['faults'])
    required={i:r for i,r in seen.items() if i>=first['slot']}
    marks={r['event']:r['degree'] for r in seen.values()}
    target=dict(packet,config=dict(cfg,round022=dict(cfg['round022'],landings=marks)))
    try:
        with earlier(base,required):
            p=g.handle(target,respond)
        g.prove(base,p,first['start'],cfg['rh_options']['omit'])
    except (AssertionError,ValueError,legacy06.Rejected) as exc:
        if len(exc.args)>1 and exc.args[0]=='No verified reading':
            msg=exc.args[1][0]['stage']
        else:
            msg=str(exc)[:120] or 'Rejected'
        trace['extra']=dict(accepted=False,reason=msg)
        return base
    p['round022']['extra']=dict(accepted=True,pinned=len(g.commitments(base,first['start'])))
    return p


def inspect(p):
    data=keyaudit.decode(reader.verified28(p))
    clock=keyaudit.clock(data[1])
    times=[]
    for r in p['round024']['details']['approaches']:
        assert not r['faults']
        j=r['slot']
        a,b=p['structure'][j:j+2]
        held,=set(a['voicing'])&set(b['voicing'])
        t,u=r['start'],r['join']
        v=round(960*(b['t']+b['d']))
        crossing,=[(on,off,k) for on,off,k,h in data[0] if h==2 and k==held and on<u<off]
        times.append([round(longest(data[0],x,y,s['voicing'],s['b'],crossing,clock)/960000,3)
                      for x,y,s in ((t,u,a),(u,v,b))])
    return times


def run():
    summary=Counter()
    rows=[]
    for panel in ('pilot','test'):
        for i,(item,r) in enumerate(zip(FROZEN[panel],refs(panel,'reserved'),strict=True)):
            if not any(g['issues'] for g in r.get('guides',[])) and 'declined' not in r:
                continue
            cfg=item['cfg']
            if 'declined' in r:
                assert r['declined']==['MR09 committed motions']
                length=len([s for s in cfg['text'].split() if s!='|'])
                p=reader.chains(**cfg,light=[length-1])
                out=dict(accepted=all(not x['faults'] for x in p['round024']['details']['approaches']),
                         unplayed=True,light=[length-1])
            else:
                with patch.object(g,'plan',additional):
                    p=reader.chains(**cfg)
                out=p['round024']['extra']
            if out['accepted']:
                out['overlap_ms']=inspect(p)
                out['all80']=all(min(t)>=80 for t in out['overlap_ms'])
                assert len(out['overlap_ms'])==cfg['passes']
            else:
                assert p['round024']['sha256']==r['midi']
            summary[out.get('reason','recovered' if out.get('unplayed') else 'accepted')]+=1
            rows.append(dict(panel=panel,index=i,design=item['design'],midi=p['round024']['sha256'],**out))
    print(summary)
    assert len(rows)==35
    result=dict(model=player.name,code=sha256(Path(__file__).read_bytes()).hexdigest(),summary=summary,rows=rows)
    (HERE/'results.json').write_text(json.dumps(result,indent=1)+'\n')


if __name__=='__main__':
    run()
