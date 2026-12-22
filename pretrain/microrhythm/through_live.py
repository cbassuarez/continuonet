"""MR08. The next planned step can complete a shake across the change of bass."""
from cadence_span import ending
import close_policy as c
from schulenberg_free import read,save,assess10,keyaudit,validate,digest,figcheck
from close_trial import OUT as PREV
from contextlib import contextmanager
import traceback

OUT=PREV.parent/'micro-08'


def place(p,i,events):
    line=p.log[-1]
    h=line.get('close07')
    if not h or h.get('result')!='played' or h['role']!='approach':return events
    env=p.env
    if h['arrival']!=i+1 or i+1>=len(env.sl):return events
    rank=line['rank']
    keys=h['keys']
    source=keys[0];dest=env.path[i+1][rank]
    if (source not in env.leave[i] or dest not in env.enter[i+1] or
            dest in env.carry[i+1] or source!=env.path[i][rank] or h['end']!=p.b):
        return events
    if ('cantizans',rank,source,dest) not in c.cadence9.motions(
            env.sl[i],env.sl[i+1],env.path[i],env.path[i+1]):return events
    at=h['onsets'];kb=p.kb
    ts=ending(keys,at[0],p.b,dest,kb.sec,kb.ticks,c.adapter.model(),
              [p.seed,i,8008],kb.sec(at[-1]-at[0]))
    if ts is None:return events
    # Change the timing of the existing keys alone. The next event has
    # not played. The existing resolution guard owns the upcoming attack.
    updates={t:(u,ts[j+1]-kb.ticks(.014) if j+1<len(ts) else p.b)
             for j,(t,u) in enumerate(zip(at,ts,strict=True))}
    altered=[(*updates[a],m,hand,kind,fixed) if kind=='close07' else (a,b,m,hand,kind,fixed)
             for a,b,m,hand,kind,fixed in events]
    if not c.grips04.feasible(p,i,altered):return events
    line['through08']=dict(earlier=at,onsets=ts,source=source,destination=dest,
        rank=rank,boundary=p.b,keys=keys,slot=i)
    h['onsets']=ts
    line['onsets']=ts
    return altered


@contextmanager
def connected():
    old=c.offer
    def wrapped(p,i,*args):
        return place(p,i,old(p,i,*args))
    try:
        c.offer=wrapped
        yield
    finally:c.offer=old


def verify(p,data,earlier,uid,proof):
    ns,tm,ppq=keyaudit.decode(data)
    es,et,eq=keyaudit.decode(earlier)
    assert ppq==eq==960
    ms=lambda t:keyaudit.clock(tm)(t)/ppq/1000
    checks=[]
    for line in p['voicelines']:
        if 'through08' not in line:continue
        h=line['through08']
        idx=h['slot']
        end=h['boundary']
        a=h['onsets'];m=h['keys']
        for t,k in zip(a+[end],m+[h['destination']],strict=True):
            assert any(x==t and pitch==k and hand==2 for x,y,pitch,hand in ns)
        assert any(x==a[-1] and y==end and pitch==m[-1] and hand==2 for x,y,pitch,hand in ns)
        assert p['structure'][idx+1]['voicing'][h['rank']]==h['destination']
        assert all(ms(v)-ms(u)>=145 for u,v in zip(a,a[2:]+[end]))
        assert line['heard20']['attacks']>=len(m)
        checks.append(dict(**h,arrival_time=round(.13+ms(end)/1000,4),
            previous_ms=round(ms(end)-ms(h['earlier'][-1]),1),
            final_ms=round(ms(end)-ms(a[-1]),1),
            other_held=[pitch for x,y,pitch,hand in ns if hand==2 and x<end<y]))
    proof['joined']=checks
    if checks:
        first=checks[0]
        before=first['onsets'][0]
        assert [n for n in es if n[0]<before]==[n for n in ns if n[0]<before]
        assert [q for q in et if q[0]<first['boundary']]==[q for q in tm if q[0]<first['boundary']]
        def motion(seq):
            return [k for a,b,k,h in seq if h==2 and before<=a<first['boundary'] and k in first['keys']]
        assert motion(es)==motion(ns)==first['keys']
        assert data!=earlier
    else:assert data==earlier
    report=c.figures.read(p['written'],p['key'],p['meter'])
    assert figcheck.check(p['written'],p['sig'],p['events'],.01)['misses']==[]
    assert report['length']==p['length']
    if uid=='51c':
        held=[]
        for i,s in enumerate(p['structure']):
            if s['text']!='4':continue
            x=round(s['t']*ppq);y=round((s['t']+s['d'])*ppq)
            matches=[(m,n) for a,b,m,h in ns if h==2 and a<x and b==y and m%12==s['degrees'][4]
                    for u,v,n,z in ns if z==2 and u==y and m-n in (1,2)
                    and n%12==p['structure'][i+1]['degrees'][3]]
            assert matches
            held.append(matches[0])
        assert len(held)==14
        proof['held']=held


def main():
    summary={}
    for uid in ['51c','312','44','38','36','45']:
        ref=PREV/'live'/uid/'auto'
        row=read(ref/'checks.json')
        dst=OUT/'live'/uid
        dst.mkdir(parents=True,exist_ok=True)
        proof=dict(passed=False,config=row['config'],settings=row['settings'])
        prior=(ref/'piece.mid').read_bytes()
        try:
            with connected():
                p=c.perform(row['config'],**row['settings'])
            data=assess10.encode(p)
            (dst/'piece.mid').write_bytes(data)
            save(dst/'performance.json',p)
            proof.update(midi=digest(data),changed=data!=prior)
            validate(uid,p,data,proof)
            verify(p,data,prior,uid,proof)
            # Check restoration of private hook and byte equivalence of the control.
            assert assess10.encode(c.perform(row['config'],**row['settings']))==prior
            proof.update(passed=True,matched_control=True)
        except Exception:proof['error']=traceback.format_exc()
        save(dst/'checks.json',proof)
        summary[uid]={k:proof.get(k) for k in ('passed','changed','matched_control','joined')}
        print(uid,proof['passed'],proof.get('changed'),[h['slot'] for h in proof.get('joined',[])],
              proof.get('error','')[-360:],flush=True)
    save(OUT/'live/summary.json',summary)
    assert all(v['passed'] for v in summary.values())


if __name__=='__main__':main()
