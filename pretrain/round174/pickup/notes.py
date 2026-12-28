def options(p,i,events):
    from r122 import speak122
    from r083 import intent83
    from r034 import commit34
    state=speak122._request.get()
    if not state or not i or p is None or not p.kb.cad:return
    e=p.env;kb=p.kb
    if i+1>=len(e.sl) or e.organ or not e.guarded:return
    s,z,y=e.sl[i-1:i+2]
    if not e.sl[0].beat or z.beat or s.cycle!=z.cycle or not s.beat:return
    sig=e.tag.get('time_signature')
    if not sig:return
    n,d=sig
    bar=n*4/d
    if abs(s.beat+s.d-bar)>1e-6 or abs(z.t+e.sl[0].beat-bar)>1e-6:return
    if state.get('keep') is not None and y.event>=state['keep']:return
    if i-1 in state['fixed'] or i in state['fixed']:return
    if s.b!=z.b or s.role!=z.role or s.role not in ('_','53','6') or s.part or z.part:return
    if s.event==z.event or e.path[i-1]!=e.path[i] or len(e.path[i])!=3:return
    if any(j in kb.cad.starts or j in kb.cad.land or intent83.prior(j) or
           e.score[e.sl[j].event]['multi'] or e.enter[j] or e.leave[j] or e.carry[j] or
           getattr(e.sl[j],'to_end',False) or getattr(e.sl[j],'hemi',0)
           for j in (i-1,i)):return
    if any(r.get('prior') or r.get('simplified') or any(k in r for k in
           ('inside107','flow54','open_passage','clausula09','grip04','dance119','touch119','return70'))
           for r in p.log[-2:]):return
    if any(h=='R' and kb.sec(a-p.a)<.100 for a,u,m,h,k,f in events):return
    grip=sorted(e.path[i])
    live=[r for r in p.held if r['a']<p.a<r['u'] and r['hand']=='R']
    if sorted(r['m'] for r in live)!=grip:return
    limit=commit34.promises(p.log)
    start=round(s.t*960)
    # Measure actual time on each side, including expressive changes in tempo.
    scale=960*1e6
    from keyaudit import clock
    at=clock(p.tempo15)
    seconds=(at(p.a)-at(start))/scale
    compound=n>3 and n%3==0 and d==8
    pulse=(3 if compound else 1)*4/d
    gap=max(.065,min(.115,.18*seconds))
    end=p.a-round((p.a-start)*gap/seconds)
    for r in live:
        a,u,m=r['a'],r['u'],r['m']
        if r['i']!=i-1 or r['kind'] not in ('place','spread') or limit.get((a,m),0)>end:continue
        if m in e.carry[i+1] or any(w==m for t,v,w,*_ in events):continue
        if (at(end)-r['onset'])/scale<.15 or kb.sec(u-p.a)<.12:continue
        rank=grip.index(m)
        top=int(rank==2)
        late=(a-start)/(p.a-start)
        fast=max(0,1-seconds)
        feats=[1,s.d,s.d/pulse,int(compound),int(n==3),seconds,gap,late,
               (m-s.b)/12,int((m-s.b)%12 in (3,4)),int(m%12==s.b%12),top,int(rank==0),
               int(r['kind']=='spread'),int(m in e.path[i+1]),abs(y.b-z.b)/12,z.d/pulse,state['level'],
               top*fast,late*fast,kb.sec(u-p.a),late*s.d/pulse,top*z.d/pulse]
        yield dict(rank=rank,m=m,end=end,edge=p.a,at=a,x=list(map(float,feats)))


def stable(base,trial,proposal):
    """Only one lifted and renewed key. Everything else stays in place."""
    import reader
    keys=('expanded','seed','key','time_signature','length','structure','bass','instrument','registration')
    if any(base[k]!=trial[k] for k in keys):return False
    def decisions(plan):
        return [(t['mpb'],t['action'],t['mode']) for t in plan['trajectory']]
    if decisions(base)!=decisions(trial):return False
    m=proposal['m']
    a,u,x=proposal['at'],proposal['end'],proposal['edge']
    if not a<u<x:return False
    def grips(plan):
        return {(r['hand'],r['pitch'],r['tick']):r for r in plan['fingering']['assignments']}
    before,after=grips(base),grips(trial)
    if len(before)!=len(base['fingering']['assignments']) or len(after)!=len(trial['fingering']['assignments']):return False
    old=before.get(('R',m,a))
    if not old or 'transfer' in old or old['end']<=x or ('R',m,x) in before:return False
    before['R',m,a]=dict(old,end=u)
    before['R',m,x]=dict(old,tick=x)
    if before!=after:return False
    def notes(plan):
        return sorted((n['hand'],n['m'],round(n['on']*960),round(n['end']*960)) for n in plan['actions'])
    actual=notes(base)
    target=('R',m,a,old['end'])
    if target not in actual:return False
    actual.remove(target)
    actual.extend([('R',m,a,u),('R',m,x,old['end'])])
    if sorted(actual)!=notes(trial):return False
    # A joined section can acquire different fingers when it is attached to
    # the preceding hand. Also check the signed physical record at that cut.
    left,right=[b['round024'].get('join29') for b in (base,trial)]
    if bool(left)!=bool(right):return False
    if left:
        if any(left[k]!=right[k] for k in ('before','keep','pause_ms','edits','resolved')):return False
        b,t=[j['after']['body'] for j in (left,right)]
        if b['starts']!=t['starts'] or b['owed']!=t['owed']:return False
        ref,got=b['physical'],t['physical']
        if any(ref[k]!=got[k] for k in ref if k!='rows'):return False
        origin=b['starts'][-1]
        def signed(rows):
            return {(n['tick'],n['pitch'],n['track']):n for n in rows}
        expected=signed(ref['rows'])
        src=expected.get((origin+a,m,2))
        if not src or 'transfer' in src or src['end']<=origin+x or (origin+x,m,2) in expected:return False
        expected[origin+a,m,2]=dict(src,end=origin+u)
        expected[origin+x,m,2]=dict(src,tick=origin+x)
        if len(expected)!=len(got['rows']) or expected!=signed(got['rows']):return False
    reader.verified24(trial)
    return True
