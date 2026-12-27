"""One isolated reader process, checking each proposed and committed automatic update."""
from contextlib import contextmanager
from collections import Counter
from pathlib import Path
from unittest.mock import patch
from copy import deepcopy
import sys,json,math
sys.path.insert(0,str(Path(__file__).resolve().parent))
import proof as f
from invalid import reset
REF='b4af0dbef8fefca3c6237e7d8b05fb71b2b834359f58141bcbf888295addbf74'


@contextmanager
def observe():
    from r042 import memory42
    original=memory42.gate
    hits=[]
    def gate(player,i,logits,noise):
        values=logits.copy()
        draw=(logits+noise).tolist()
        active=memory42._active.get()
        chosen=original(player,i,logits,noise)
        s=player.env.sl[i]
        if 'draw42' in player.log[-1]:
            assert active and i>0 and player.pool20
            past,keep,site=active
            assert keep is None or s.event<keep
            assert past+s.event>=8 and s.event>0
            assert not (i in player.omit or i in player.forced or player.due or player.pending)
            assert not (player.env.carry[i] or player.env.leave[i] or player.env.enter[i])
            assert not any(n['u']>player.a for n in player.held)
            assert len(player.env.parts[s.event])==1
            assert s.d in (.5,1.,2.) and s.event<player.env.n*player.env.cycles
            assert i+3<len(player.env.sl)
            assert draw==player.log[-1]['draw42']
            if site:
                assert s.event==site['event']
                values+= [0.,-site['delta']/2,site['delta']/2]
            hits.append((s.event,i,draw,bool(site)))
        assert values.tolist()==chosen.tolist()
        return chosen
    with patch.object(memory42,'gate',gate):
        yield hits
    assert memory42.gate is original


def state_at(old,j):
    records=old['past']+old['observations'][:j]
    recent=[]
    for r in reversed(records[-16:]):
        if r is None:break
        recent.insert(0,r)
    return recent


def proof_offers(p,old,hits):
    """Evaluate prior opportunities against the ordinary R041 performance only."""
    trace=p['round024']
    log=trace.get('memory42')
    if log is None:return []
    assert log['reference']==old['midi']
    assert log['status'] in ('accepted','declined','unchanged')
    found=[]
    for offer in log['offers']:
        i,j=offer['slot'],offer['event']
        assert 0<j<old['total'] and i not in old['omission']
        assert not set(old['guard']).intersection([j-1,j,j+1])
        assert p['structure'][i]['event']==j
        earlier=state_at(old,j)
        src=old['observations'][j]
        lag=next(d for d in (16,8) if len(earlier)>=d and earlier[-d]['written']==src['written'])
        assert lag==offer['lag'] and offer['depth']==len(earlier)
        assert offer['cue']==int(.5+earlier[-lag]['x'][0])
        delta=f.score(earlier)
        assert math.isclose(delta,offer['delta'],abs_tol=1.e-12,rel_tol=0)
        assert old['entries'][i]==('free','plain','ornament')[offer['baseline']]
        # Multiple native attempts can reach the same draw. Keep only one actual
        # baseline winner, and demand that the tilted winner used identical noise.
        def consistent(draw):
            x,y,z=draw
            tilted=[x,y-delta/2,z+delta/2]
            return (max(range(3),key=draw.__getitem__)==offer['baseline']
                    and max(range(3),key=tilted.__getitem__)==offer['choice'])
        valid=[draw for e,k,draw,test in hits if not test and (e,k)==(j,i) and consistent(draw)]
        assert valid
        found.append(dict(event=j,lag=lag,delta=round(delta,10),depth=len(earlier),
                          cue=offer['cue'],changed=offer['baseline']!=offer['choice']))
    events=[r['event'] for r in found]
    assert events==sorted(set(events))
    attempted=[r['event'] for r in log['attempts']]
    assert len(attempted)<=2
    assert attempted==[r['event'] for r in found if r['changed']][:len(attempted)]
    if log['status']=='accepted':assert log['event']==attempted[-1]
    return found


def stable(old,p,v):
    from r024.ledger24 import fingerprint
    current=f.serial(f.view(p,v))
    tr=p['round024']
    log=tr.get('memory42') or {}
    for name in ('identity','omission','tempo','guard','total','pause'):
        assert old[name]==current[name],name
    if log.get('status')!='accepted':
        for name in ('midi','assignments','token','notes','physical','observations','entries'):
            assert current[name]==old[name],name
        return
    assert current['midi']!=old['midi']
    j=log['event']
    times=[round(t*960) for m,t,*_ in p['bass']]+[round(p['length']*960)]
    start,end=times[j:j+2]
    assert old['observations'][:j]==current['observations'][:j]
    def frozen(x,y,h):
        return (h!=2 or x<start or
                any(x<times[k+1] and y>times[k] for k in old['guard']))
    def snapshot(rows,origin=0):
        return sorted(fingerprint(a) for a in rows if frozen(a['tick']-origin,a['end']-origin,a['track']))
    assert snapshot(old['assignments'])==snapshot(current['assignments'])
    def upper(record):
        return [m for t,u,m,h in record['notes'] if h==2 and start<=t<end]
    assert upper(old)!=upper(current)
    if 'before' in log:assert log['before']==upper(old) and log['after']==upper(current)
    if v['physical']:
        a,b=old['physical'],current['physical']
        assert a['cut']==b['cut'] and a['tempo']==b['tempo']
        origin=v['trace']['after']['body']['starts'][-1]
        assert snapshot(a['rows'],origin)==snapshot(b['rows'],origin)
        def retained(part):
            return [m for t,u,m,h in sorted(map(f.note,part['rows'])) if h==2 and start<=t-origin<end]
        assert retained(a)!=retained(b)


def one(cfg,token,old):
    from r029 import join29
    reset()
    with observe() as hits:
        p,v=f.request(cfg,token)
    reset()
    tr=p['round024']
    log=tr.get('memory42')
    if any(k in cfg for k in ('projection','study','clauses','stroke')):
        assert not log and not hits
    stable(old,p,v)
    offers=proof_offers(p,old,hits)
    if 'projection' not in cfg:
        join29.complete(p,join29.sevenths(p,None),v['assignments'])
    return p,v,dict(midi=tr['sha256'],status=log['status'] if log else 'no report',
                    offers=offers,attempts=log['attempts'] if log else [],
                    carried=len(v['past']),played=v['total'],resets=sum(x is None for x in v['current']))


def main(path):
    import collections
    seal=f.enter(path)
    data=(f.LOCAL/'reference.json').read_bytes()
    assert f.sha(data)==REF
    prior=json.loads(data)
    results={}
    saved={}
    for title,inputs in f.cases():
        chain=[]
        token=None
        for step,(cfg,old) in enumerate(zip(inputs,prior['rows'][title],strict=True)):
            p,v,r=one(cfg,token,old)
            chain.append(r)
            if step==len(inputs)-1 and title in ['chain8-plain','chain8-stroke','chain16-plain','compound','steps']:
                saved[title]=(cfg,token,old,r,p)
            token=v['trace']['after'] if v['trace'] else None
            if title=='rest' and step==1:assert v['current'][2] is None
            if title=='bare' and step==1:assert v['current'][2]['x'][0]==-.5
        if title.startswith(('held','split','preview')) or title in ('rest','different','marked','compound-study'):
            assert not r['offers']
        if title=='omit':assert all(o['event']!=10 for o in r['offers'])
        results[title]=chain
        print(title,r['status'],len(r['offers']),flush=True)
    import reader
    order=['chain16-plain','chain8-plain','steps','chain8-stroke','compound','chain8-plain']
    for k in order:
        cfg,token,old,r,p=saved[k]
        q,_,again=one(cfg,token,old)
        assert r==again and reader.verified42(p)==reader.verified42(q)
        assert p['round024']['evidence']==q['round024']['evidence']
    rows=[r for chain in results.values() for r in chain]
    totals=dict(requests=len(rows),offer_count=sum(len(r['offers']) for r in rows),
                status=Counter(r['status'] for r in rows),repeated=order)
    report=dict(seal=seal,reference=REF,sources=f.PINS,script=f.sha(Path(__file__).read_bytes()),
                proof=f.sha(Path(f.__file__).read_bytes()),totals=totals,rows=results)
    (f.HERE/(seal[:12]+'-guard.json')).write_text(json.dumps(report,indent=1)+'\n')
    print(totals)


if __name__=='__main__':main(sys.argv[1])
