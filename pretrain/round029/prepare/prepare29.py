"""Pre-playback assignment on declined retained sevenths. Call under reader._LOCK only."""
from unittest.mock import patch

import fingers15
import keyaudit
import legacy06
import mr09
import substitution15
from r028 import ground28 as ground


_NATIVE=ground.plan
_PROVE=ground.prove


def require(ok,reason):
    if not ok:
        raise ValueError(reason)


def key(r):return r['tick'],r['end'],r['pitch'],r['track']
def finger(p):return p['fingering']['assignments']
def replace(p,rows):return dict(p,fingering=dict(p['fingering'],assignments=rows))
def raw(p):return keyaudit.decode(legacy06.encode(p))
def transfers(rows):return {key(r):r['transfer'] for r in rows if 'transfer' in r}


def graph(rows,clock):
    segments=[]
    for i,r in enumerate(rows):
        a,b,m,h=key(r)
        if h!=2:continue
        tr=r.get('transfer')
        if tr:
            x,y=tr['fingers']
            segments.extend([((a,tr['end'],m,h),i,x),((tr['start'],b,m,h),i,y)])
        else:segments.append(((a,b,m,h),i,r['finger']))
    segments.sort()
    edges,last=fingers15._graph([s for s,i,f in segments],clock,960000,1)
    return segments,edges,last


def solve(rows,clock,lo,cut,old):
    # Coordinates before the approach come from the accepted source. Transfers
    # are fixed pairs. For the stricter check add restrictions from every frozen
    # finger of the old continuation to the same editable prefix variables.
    mutable={key(r):set(fingers15.FINGERS) for r in rows if r['track']==2 and
             lo<=r['tick']<cut and 'transfer' not in r}
    if mutable:
        seg,edges,_=graph(old,clock)
        for j,links in enumerate(edges):
            _,idx,g0=seg[j]
            b=key(old[idx])
            for i,rule in links:
                _,num,f=seg[i]
                a=key(old[num])
                if a in mutable and b not in mutable:
                    mutable[a]&={h for h in fingers15.FINGERS if rule[h][g0]>=0}
                if b in mutable and a not in mutable:
                    mutable[b]&={h for h in fingers15.FINGERS if rule[f][h]>=0}
    seg,edges,last=graph(rows,clock)
    live=[]
    states={(): (0,0,0,())}
    effort=0
    for j,(s,owner,original) in enumerate(seg):
        r=rows[owner]
        allowed=mutable.get(key(r),(original,))
        if r['tick']>=cut and 'transfer' not in r:
            allowed=fingers15.FINGERS
        links=[(live.index(i),matrix) for i,matrix in edges[j] if seg[i][1]!=owner]
        keep=[i for i,v in enumerate(live) if last[v]>j]
        future={}
        for state,(before,after,cost,path) in states.items():
            prefix=tuple(state[i] for i in keep)
            for f in sorted(allowed):
                effort+=1
                if effort>100000:raise ValueError('Step budget')
                costs=[matrix[state[i]][f] for i,matrix in links]
                if min(costs,default=0)<0:continue
                token=prefix+(f,) if last[j]>j else prefix
                candidate=(before+int(f!=original and r['tick']<cut),after+int(f!=original and r['tick']>=cut),
                           cost+sum(costs),path+(f,))
                if token not in future or candidate<future[token]:future[token]=candidate
        if not future:return None
        if len(future)>4096:raise ValueError('State budget')
        live=[live[i] for i in keep]
        if last[j]>j:live.append(j)
        states=future
    result=list(rows)
    for (_,i,f),g1 in zip(seg,states[()][-1],strict=True):
        if f!=g1:
            require('transfer' not in rows[i],'Reassigned transfer')
            result[i]=dict(rows[i],finger=g1)
    return result


def simultaneous(notes,clock,lo,hi,cross,bass,grip):
    """Contiguous microseconds times PPQ with the same crossing key and exact bass."""
    on,off,held=cross
    spans=[(max(on,lo),min(off,hi))]
    for m,h in [(bass,0)]+[(k,2) for k in grip if k!=held]:
        available=[(a,b) for a,b,p,t in notes if t==h and p==m and a<hi and b>lo]
        spans=[(max(x,a),min(y,b)) for x,y in spans for a,b in available if x<b and a<y]
        if not spans:return 0
    # Validated keyboards enforce a gap on repeated key strikes.
    return max(clock(y)-clock(x) for x,y in spans)


def support(p,decoded,marks):
    notes,tempo,ppq=decoded
    clock=keyaudit.clock(tempo)
    rows=[]
    for i,mark in sorted(marks.items()):
        first,second=p['structure'][i:i+2]
        lo,cut,end=[round(t*ppq) for t in (first['t'],second['t'],second['t']+second['d'])]
        src,dst=first['voicing'],second['voicing']
        root=mark['local_pc']
        steps={0:0,5:-1 if mark['degree']=='V' else -2,10:-3}
        require(len(src)==3 and {(m-root)%12 for m in src}==set(steps),'Departure')
        require(tuple(m+steps[(m-root)%12] for m in src)==tuple(dst),'Ordered arrival')
        held=next(m for m in src if m%12==root)
        crossing=[(a,b,m) for a,b,m,h in notes if h==2 and m==held and a<cut<b]
        require(len(crossing)==1,'No single crossing')
        durations=[simultaneous(notes,clock,x,y,crossing[0],s['b'],s['voicing'])
                   for x,y,s in ((lo,cut,first),(cut,end,second))]
        require(min(durations)>=80000*ppq,'Insufficient overlap')
        rows.append(dict(slot=i,held=held,ms=[round(v/(1000*ppq),5) for v in durations]))
    return rows


def prepare(base,trial,start,omit,marks):
    """Earlier keyed events are immutable. Only the preceding slot may choose new fingers."""
    row=next((i for i in marks if round(base['structure'][i]['t']*960)==start),None)
    require(row is not None and row>0 and row-1 not in marks and row-2 not in marks,'No free predecessor')
    previous,first=base['structure'][row-1:row+1]
    require(not previous['part'] and previous['cycle']==first['cycle'] and
            previous['event']+1==first['event'],'No single preceding slot')
    lo=round(previous['t']*960)
    x,y=raw(base),raw(trial)
    require(x[1:]==y[1:] and y[2]==960,'Clock changed')
    committed=lambda d:[n for n in d[0] if n[3]!=2 or n[0]<start]
    require(committed(x)==committed(y),'Changed prefix or bass')
    original=finger(base)
    fixed={key(r):r for r in original if r['track']!=2 or r['tick']<start}
    rows=[fixed[key(r)] if r['track']!=2 or r['tick']<start else r for r in finger(trial)]
    require(transfers(rows)==transfers(original),'Transfer mismatch')
    result=solve(rows,keyaudit.clock(y[1]),lo,start,original)
    require(result is not None,'No dual assignment')
    require(transfers(result)==transfers(original),'Transfer changed')
    new={key(r):r for r in result if r['track']!=2 or r['tick']<start}
    require(set(new)==set(fixed),'Missing earlier assignment')
    edits=[]
    for k in sorted(fixed):
        a,b=fixed[k],new[k]
        if a==b:continue
        require(a['track']==2 and lo<=a['tick']<start and 'transfer' not in a
                and dict(a,finger=b['finger'])==b,'Out of slot')
        edits.append([a['tick'],a['pitch'],a['finger'],b['finger']])
    require(edits,'No changed finger')
    planned=replace(base,[new.get(key(r),r) for r in original])
    require(substitution15.verify(*x,finger(planned)),'Invalid original')
    require(substitution15.verify(*y,result),'Invalid proposal')
    candidate=replace(trial,result)
    _PROVE(planned,candidate,start,omit)
    require(finger(candidate)==result and ground.commitments(base,lo)==ground.commitments(candidate,lo)
            and ground.commitments(planned,start)==ground.commitments(candidate,start),'Unpinned assignment')
    require(legacy06.encode(candidate)==legacy06.encode(trial),'Changed MIDI')
    require(keyaudit.scan(*y)['passed'],'Unverified keys')
    legacy06._check(candidate,legacy06.encode(candidate),candidate['mr06']['exercise'],{})
    mr09.verify(candidate,y)
    physical=ground.analyze(candidate,y)['summary']
    require(not physical['missing'] and not physical['unresolved_exact'],'Incomplete evidence')
    declared={r['event']:r['degree'] for r in marks.values()}
    require(not any(r['faults'] for r in ground.policy.inspect(candidate,declared)),'Incomplete arrival')
    evidence=support(candidate,y,marks)
    return candidate,dict(selected=True,window=[lo,start],edits=edits,overlap=evidence,
        pinned=len(ground.commitments(base,lo)),dual=True,transfers=len(transfers(result)))


def plan(base,packet,respond,*,report=None):
    """One native plan on a whole uncommitted request. Caller excludes explicit studies."""
    cfg=packet['config']
    if (cfg.get('round022')!={'mode':'cadence'} or cfg.get('clock33') is not None or
            base['round022'].get('recovered28') or not base['key'].endswith('m')):
        return _NATIVE(base,packet,respond)
    marks=ground.written(base,{})
    if not marks:
        return _NATIVE(base,packet,respond)
    declined=[]
    def inspect(reference,trial,start,omit):
        try:
            return _PROVE(reference,trial,start,omit)
        except ValueError as exc:
            if reference is base and exc.args==('Earlier finger',) and len(declined)<3:
                declined.append((trial,start,tuple(omit)))
            raise
    # Record only native refusals. Later native successes take priority over
    # every prepared alternative. No new pass through the generator.
    with patch.object(ground,'prove',inspect):
        ordinary=_NATIVE(base,packet,respond)
    original=ordinary['round022']
    audit=original.get('ground28',{})
    if ordinary is not base or audit.get('selected') or not declined:
        return ordinary
    for trial,start,omit in declined:
        try:
            candidate,proof=prepare(base,trial,start,omit,marks)
        except (ValueError,AssertionError,legacy06.Rejected) as exc:
            if report is not None:report.append(dict(reason=str(exc)[:150],omit=list(omit)))
            continue
        trace=candidate['round022']
        for row in trace['details']['approaches']:
            if row['slot'] in marks:row['clause']=marks[row['slot']]['clause']
        if 'coverage24' in original:trace['coverage24']=original['coverage24']
        trace['changed']=True
        suppressed=sorted(set(omit)-set(cfg['rh_options']['omit']))
        trace['ground28']=dict(audit,selected=True,selection='prepare29',start=start,
            held=[i for i in sorted(marks) if round(base['structure'][i]['t']*960)>=start],
            suppressed=suppressed,pinned=proof['pinned'])
        trace['prepare29']=dict(proof,source=audit['source'],suppressed=suppressed)
        if report is not None:report.append(trace['prepare29'])
        return candidate
    return ordinary
