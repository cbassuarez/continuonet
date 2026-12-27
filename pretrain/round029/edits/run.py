"""Run with an extracted R029 player. Never replace the real solve or a worker reply."""
from pathlib import Path
from collections import Counter
from copy import deepcopy
from hashlib import sha256
import json,sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from material import request,reader,MS,Q,OUT,PINS,keyaudit,substitution15
from cases import cases


def digest(value):
    return sha256(json.dumps(value,allow_nan=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def note(n):
    return n['tick'],n['end'],n['pitch'],n['track']


def offset(row,delta):
    n=dict(row,tick=row['tick']+delta,end=row['end']+delta)
    if 'transfer' in row:
        t=row['transfer']
        n['transfer']=dict(t,start=t['start']+delta,end=t['end']+delta)
    return n


def windows(config,schedule,count):
    bass=schedule['bass']
    end=bass[1:]+[schedule['length']]
    for i,(s,u) in enumerate(zip(bass,end,strict=True)):
        slot=count if config.get('finish') and i==len(bass)-1 else i%count
        if slot in config.get('silent',[]):
            yield i,s,u,'rest'
        for j,a,b,mode in config.get('hands',[]):
            if slot==j:
                yield i,s+a*(u-s),s+b*(u-s),mode


def obligations(p,part,keep,edits):
    notes=[note(n) for n in part['rows']]
    slots=p['structure']
    cut=part['cut']
    lin=[x for x in notes if x[3]==2]
    def occupied(m,a,b):
        return 5*sum(max(0,min(v,b)-max(u,a)) for u,v,k,_ in lin if k==m)>=b-a
    carried=[]
    for i,(a,b) in enumerate(zip(slots,slots[1:])):
        if set(a['degrees'])!={7,6,3} or set(b['degrees'])!={8,5,3}:
            continue
        start,t,end=round(Q*a['t']),round(Q*b['t']),round(Q*(b['t']+b['d']))
        if t>=cut:
            continue
        faults=[]
        root=b['b']%12
        held=[]
        if not any(m==b['b'] and s==t and h==0 for s,e,m,h in notes):
            faults.append('bass')
        heard={m%12 for u,v,m,h in lin if u<=t+(end-t)//5<v}
        if b['degrees'][3] not in heard or (2*root+7-b['degrees'][3])%12 in heard:
            faults.append('arrival third')
        for degree,goal,label in [(7,8,'held seventh'),(3,3,'third line'),(6,5,'sixth line')]:
            valid=False
            for x,y in zip(a['voicing'],b['voicing'],strict=True):
                if x%12!=a['degrees'][degree] or y%12!=b['degrees'][goal]:
                    continue
                if degree==7:
                    held.extend((x,u,v) for u,v,k,h in lin if k==x==y and u<t<v)
                    valid=bool(held)
                else:
                    valid=(x-y in (1,2) if degree==3 else x-y==3) and occupied(x,start,t) and occupied(y,t,end)
                if valid:
                    break
            if not valid:
                faults.append(label)
        label=next((r['faults'] for r in p['round024']['details']['approaches'] if r['slot']==i),None)
        carried.append(dict(event=b['event'],join=t,held=held,faults=faults,source_faults=label,
                            directed_edit=a['event'] in edits or b['event'] in edits))
    internal=[]
    due=set()
    for i in range(1,len(slots)):
        t=round(Q*slots[i]['t'])
        if t>cut:
            continue
        motions=[(r,slots[a]['voicing'][r],slots[b]['voicing'][r]) for a,b,_,_,r in p['counterpoint']['required_motion'] if b==i]
        motions.extend((r,x,y) for v in p['cadential']['cadences'] if v['arrival']==i for _,r,x,y in v['motions'])
        for r,x,y in motions:
            source=any(m==x and v==t for u,v,m,h in lin)
            if t==cut:
                if source:
                    due.add((r,y))
                continue
            target=any(m==y and u==t for u,v,m,h in lin)
            if not source or not target:
                internal.append(dict(tick=t,rank=r,source=source,target=target,
                         directed_edit=slots[i-1]['event'] in edits or slots[i]['event'] in edits))
        if t==cut:
            line=p['voicelines'][i-1]
            if line.get('action')=='bind' and any(x[2]==line['keys'][-2] and 0<=cut-x[1]<=55 for x in lin):
                due.add((line['rank'],line['keys'][-1]))
    return carried,internal,sorted(due)


def execute(group,label,count,jobs):
    result=dict(group=group,label=label,jobs=[])
    witness=[]
    tempo=[]
    events=[]
    token=None
    elapsed=0
    cursor=0
    for i,cfg in enumerate(jobs):
        keep=cfg['passes']*count if i+1<len(jobs) else None
        before=deepcopy(token)
        req=dict(cfg,tries=1,continuation=dict(after=token,keep=keep))
        reply,p=request(req)
        assert token==before
        if 'error' in reply:
            result.update(refused=i,reason=reply['error'])
            assert 'join29' not in reply
            break
        trace=reply['join29']
        assert trace['before']==(token['digest'] if token else None)
        assert trace['keep']==keep and trace['source']==reply['sha256']
        old=token['body']['owed'] if token else []
        assert trace['resolved']==old
        token=trace['after']
        state=token['body']
        assert state['stages']==i+1 and state['closed']==(keep is None)
        assert digest(state)==token['digest'] and state['starts']==[0]
        part=state['physical']
        notes,clock,ppq=keyaudit.decode(reader.verified29(p))
        assert ppq==Q
        seconds=keyaudit.clock(clock)
        assert all(abs(seconds(round(x[1]*Q))/(MS*1000)-a)<1e-8 for x,a in zip(p['bass'],reply['bass'],strict=True))
        assert abs(seconds(round(p['length']*Q))/(MS*1000)-reply['length'])<1e-8
        cut=reply['bass'][keep] if keep else reply['length']
        assert part['cut']==round((p['bass'][keep][1] if keep else p['length'])*Q)
        assert part['tempo']==[[a,v]for a,v in clock if a<part['cut']]
        issued=part['rows']
        assert len(issued)==trace['notes']
        assert all(r['tick']>=0 and r['end']<=part['cut'] for r in issued)
        resolved=[]
        for rank,m in old:
            attack=any(k['pitch']==m and k['track']==2 and k['tick']==0 for k in issued)
            resolved.append(attack and p['structure'][0]['voicing'][rank]==m)
        intervals=[(j,a,b,k) for j,a,b,k in windows(req,reply,count) if a<cut]
        changed=set(j for j,_,_,_ in intervals)
        local=keyaudit.clock(part['tempo'])
        actions=[(m,a,min(cut,b),u) for m,a,b,u in reply['notes'] if not keep or a<cut-.01]
        hand=[(n['pitch'],local(n['tick'])/(MS*1000),local(n['end'])/(MS*1000),n['track']) for n in issued]
        issues=[]
        for j,a,b,mode in intervals:
            right=[(m,on,off)for m,on,off,h in hand if h==2 and on<b-1.e-8 and off>a+1.e-8]
            left=[(m,on,off)for m,on,off,h in hand if h!=2 and on<b-1.e-8 and off>a+1.e-8]
            if mode=='rest' and (right or left):
                issues.append([j,'rest audible'])
            if mode in ('solo','tacet') and right:
                issues.append([j,'upper contact under bare direction'])
            if mode=='unison' and any(not any(k==m+12 and abs(u-max(a,t))<1e-8 and abs(v-min(b,z))<1e-8
                                            for k,u,v in right) for m,t,z in left if z>a+.01 and t<b-.01):
                issues.append([j,'missing octave'])
        pause=trace['pause_ms']
        if pause:
            tempo.append((cursor,480000))
            cursor+=2*pause
            elapsed+=pause/1000
        events.extend((m,a+elapsed,b+elapsed)for m,a,b,u in actions)
        witness.extend(offset(r,cursor) for r in issued)
        tempo.extend((t+cursor,u)for t,u in part['tempo'])
        cursor+=part['cut']
        elapsed+=cut
        raw=sorted(map(note,witness)),tempo,Q
        assert keyaudit.scan(*raw)['passed'] and substitution15.verify(*raw,witness)
        clock=keyaudit.clock(tempo)
        played=sorted((m,clock(a)/(MS*1000),clock(b)/(MS*1000)) for a,b,m,h in raw[0])
        drift=max([abs(clock(cursor)/(MS*1000)-elapsed)]+[max(abs(m-n),abs(a-u),abs(b-v))
              for (m,a,b),(n,u,v) in zip(sorted(events),played,strict=True)])
        assert drift<1e-8
        carried,internal,expected=obligations(p,part,keep,changed)
        offered=list(map(tuple,state['owed']))
        missing=sorted(set(expected)-set(offered))
        source=sorted((a,min(b,part['cut']),m,h)for a,b,m,h in notes if not keep or seconds(part['cut'])-seconds(a)>10*MS)
        result['jobs'].append(dict(seed=cfg['seed'],keep=keep,mode=trace['mode'],wait=pause,
                source=reply['sha256'],schedule=digest(actions),ledger=digest(part),
                source_edited=source!=sorted(map(note,issued)),issues=issues,
                slots=sorted(changed),moves=carried,internal=internal,missed=missing,pledges=offered,
                resolved=resolved,contacts=len(issued),transfers=sum('transfer'in n for n in issued),drift=drift))
    result['complete']=len(result['jobs'])==len(jobs)
    return result


def main():
    results=[]
    samples=list(cases())
    for args in samples:
        r=execute(*args)
        print(r['group'],r['label'],r.get('refused','ok'),[w['faults'] for j in r['jobs'] for w in j['moves'] if w['faults']],flush=True)
        results.append(r)
    jobs=[j for r in results for j in r['jobs']]
    moves=[m for j in jobs for m in j['moves']]
    summary=dict(chains=len(results),complete=sum(r['complete'] for r in results),jobs=len(jobs),
                 contacts=sum(j['contacts'] for j in jobs),transfers=sum(j['transfers'] for j in jobs),
                 edited=sum(j['source_edited'] for j in jobs),resolved=sum(sum(j['resolved']) for j in jobs),
                 unresolved=sum(j['resolved'].count(False) for j in jobs),lost=sum(len(j['missed'])for j in jobs),
                 max_drift_s=max(j['drift'] for j in jobs),projected_issues=sum(len(j['issues'])for j in jobs),
                 internal=sum(len(j['internal']) for j in jobs),sevenths=len(moves),
                 faults=sum(bool(m['faults'])for m in moves),groups={})
    for g in sorted(set(r['group'] for r in results)):
        pool=[r for r in results if r['group']==g]
        summary['groups'][g]=dict(complete=sum(r['complete']for r in pool),total=len(pool))
    report=dict(pins=PINS,inputs=digest(samples),summary=summary,rows=results)
    print(summary,flush=True)
    dest=HERE/(PINS['player'][:12]+'-'+PINS['bridge'][:8]+'.json')
    dest.write_text(json.dumps(report,indent=1,allow_nan=False)+'\n')


if __name__=='__main__':
    main()
