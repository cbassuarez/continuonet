"""A private, sparse lasso preference adjustment in the native rehearsal path."""
from contextvars import ContextVar
from collections import Counter
from functools import wraps,lru_cache
from pathlib import Path
import json
import gesture176 as g
import keyaudit,substitution15,grips04
from r174.pickup import drafts
from r122 import speak122
from playing import shared_grip

observer=ContextVar('observer176',default=None)
def log(*items):
    output=observer.get()
    if output is not None:output.append(items)
@lru_cache(1)
def model():
    data=json.loads(Path(__file__).with_name('weights176.json').read_bytes())
    if data['axes']!=list(g.AXES):raise ValueError('Mismatched lasso features')
    return data
def options(base,rule):
    ids=rule['ids']
    row=g.vector(base,ids)
    weights=[v+rule['offset'].get(str(i),0.)for i,v in enumerate(model()['w'])]
    for gain,kind,new in g.ranked(row,weights,rule['axes']):
        edits={idx:(a,b)for idx,a,b in zip(ids,row,new) if a!=b}
        if edits:yield gain,kind,edits

def witnessed(base,edits):
    """Audit a prospective trial on the full played hand, after projected lifts."""
    import reader
    notes,time,unit=keyaudit.decode(reader.verified24(base))
    patch={(x[0],x[1],x[2],2):(*y[:3],2) for x,y in edits.values()}
    if not patch.keys()<=set(notes):return False
    planned=sorted(patch.get(n,n) for n in notes)
    if not keyaudit.scan(planned,time,unit)['passed']:return False
    return substitution15.solve(planned,time,unit)['passed']

def project(p,i,events,edits):
    changes=[(a,b)for a,b in edits.values() if a[5]==i]
    if not changes:return events
    trial=list(events); row=p.log[-1]
    times={}
    for old,new in changes:
        x,u,m,kind,hand=old[:5]
        if hand!='R':return events
        # An unchanged release may have been lengthened by the next slot.
        hit=[j for j,(a,b,k,h,t,*_)in enumerate(events)if (a,k,h,t)==(x,m,hand,kind)]
        if len(hit)!=1:return events
        j=hit[0];a,b,k,*rest=events[j]
        if new[1]!=u and b!=u:
            if b>p.b or u>p.b or abs(u-b)>p.kb.ticks(.075):return events
        trial[j]=(new[0],b+new[1]-u,new[2],*rest)
        times[x,m]=new[0],new[2]
    if not grips04.feasible(p,i,trial):
        # Some native slots contain provisional releases/attacks that are
        # already constrained by preceding held keys. Audit the actual bed.
        from copy import copy
        probe=copy(p.kb)
        probe.keys=p.kb.keys.copy()
        probe.groups=[(t,keys.copy()) for t,keys in p.kb.groups[-2:]]
        probe.notes=[];probe.count=p.kb.count.copy()
        try:probe.commit(trial,i,p.b)
        except ValueError:return events
        if not all(any(n['m']==y[2] and n['a']==y[0] for n in probe.notes) for _,y in changes):return events
        # witnessed() already checked the full projected releases. The
        # native hand must still generate them and pass its own verifiers.
    if 'onsets' in row and 'keys' in row:
        onset=list(row['onsets']);keys=list(row['keys'])
        actual=[times.get((a,m),(a,m)) for a,m in zip(onset,keys)]
        if any(b[0]<=a[0] for a,b in zip(actual,actual[1:])):return events
        if [x[1] for x in actual]!=keys:return events
        row['onsets']=[x[0] for x in actual]
        timing=row.get('timing')or {}
        if 'prefix_gaps' in timing:
            timing['prefix_gaps']=[p.kb.sec(b-a) for a,b in zip(row['onsets'],row['onsets'][1:1+len(timing['prefix_gaps'])])]
        if row.get('continuation86'):
            c=row['continuation86'];c['returns']=[a for a,m in actual[1:] if m==c['pitch']]
    if row.get('soprano_cycle') and any(x[2]!=y[2] for x,y in changes):
        phrase=row['soprano_cycle']
        if any(x[0]-p.a in phrase['planned'] for x,y in changes if x[2]!=y[2]):return events
    row['local176']=True
    return trial

def check(old,new,edits,masks):
    import reader,acoustics11
    for k in ('seed','key','instrument','meter','length','time_signature','structure','bass','expanded','registration','counterpoint'):
        if old[k]!=new[k]:return k
    def path(p):return [(t['mpb'],t['action'],t['mode'])for t in p['trajectory']]
    if path(old)!=path(new):return 'path'
    if len(old['actions'])!=len(new['actions']):return 'count'
    a=sorted(range(len(old['actions'])),key=lambda k:old['actions'][k]['on'])
    b=sorted(range(len(new['actions'])),key=lambda k:new['actions'][k]['on'])
    ranks=list(acoustics11.registered(old));newr=list(acoustics11.registered(new))
    permitted={j:i for i,ids in enumerate(masks)for j in ids}
    expected=Counter();actual=Counter()
    def ident(x):return json.dumps(x,sort_keys=True,default=lambda v:v.item())
    for j,k in zip(a,b):
        src=old['actions'][j]
        target=src
        if j in edits:
            t,u,m=edits[j][1][:3]
            target=dict(src,on=t/960,end=u/960,m=m)
        owner=permitted.get(j)
        if owner is None:
            if target!=new['actions'][k] or ranks[j]!=newr[k]:return 'outside '+str(j)
        else:
            expected[owner,ident(target),int(ranks[j])]+=1
            actual[owner,ident(new['actions'][k]),int(newr[k])]+=1
    if expected!=actual:
        log('miss',[(json.loads(s)['m'],round(json.loads(s)['on']*960),round(json.loads(s)['end']*960)) for _,s,_ in (actual-expected)][:4])
        return 'incomplete'
    def same(left,right,origin=0):
        def sig(n):return json.dumps(n,sort_keys=True,default=lambda x:x.item())
        transforms={(origin+x[0],x[2],2):(x,y) for x,y in edits.values()}
        out=[];flex=set()
        for n in left:
            match=transforms.get((n['tick'],n['pitch'],n['track']))
            if match:
                x,y=match
                if 'transfer' in n:return False
                n=dict(n,tick=origin+y[0],pitch=y[2],end=n['end'] if y[1]==x[1] else origin+y[1])
                if x[2]!=y[2]:flex.add((n['tick'],n['pitch'],n['track']))
            out.append(n)
        def secure(r):
            if (r['tick'],r['pitch'],r['track']) in flex:return sig(dict(r,finger=None))
            return sig(r)
        return Counter(map(secure,out))==Counter(map(secure,right))
    if not same(old['fingering']['assignments'],new['fingering']['assignments']):return 'fingering'
    if not shared_grip.same_boundary(old,new):
        x,y=[p['round024'].get('join29') or {} for p in (old,new)]
        if any(x.get(k)!=y.get(k) for k in ('before','keep','pause_ms','resolved','edits')):return 'entry'
        if not x or not y:return 'boundary'
        from r029 import join29
        a,b=[join29.state_of(z['after']) for z in (x,y)]
        if any(a[k]!=b[k] for k in ('starts','last','owed','stages','closed','instrument')):return 'promise'
        if any(a['physical'][k]!=b['physical'][k] for k in ('tempo','cut')):return 'clock'
    if old['round024'].get('join29'):
        x,y=[p['round024']['join29']['after']['body'] for p in (old,new)]
        if not same(x['physical']['rows'],y['physical']['rows'],x['starts'][-1]):return 'joined fingers'
    dec=keyaudit.decode(reader.verified24(new))
    if not keyaudit.scan(*dec)['passed'] or not substitution15.verify(*dec,new['fingering']['assignments']):return 'keybed'
    if not all(new['voicelines'][n[0][5]].get('local176')for n in edits.values()):return 'unissued'
    return None

def perform(read):
    @wraps(read)
    def execute(*args,**kw):
        import reader,voice15
        if kw.get('projection') or kw.get('pickup_protected') or not model()['regions']:
            return read(*args,**kw)
        slots=[]
        with reader._LOCK, drafts.drafts(slots,True):base=read(*args,**kw)
        code=g.stamp(base)
        rules=model()['regions'].get(code,())
        if not rules:return base
        log('offer',code[:10])
        # Run only the bounded combinations selected by the offline feasibility audit.
        original=speak122.before.current()
        def attempt(edits):
            if not witnessed(base,edits):return None
            def before(p,i,events):
                return project(p,i,original(p,i,events),edits)
            with reader._LOCK,drafts.drafts(slots,False),speak122.before.using(before):
                try:
                    new=read(*args,**kw)
                    reason=check(base,new,edits,[r["ids"] for r in rules])
                    if reason is None:return new
                    log('guard',reason)
                except (ValueError,AssertionError,voice15.Blocked,IndexError,KeyError) as exc:
                    log('reject',type(exc).__name__,str(exc)[:60])
            return None
        if model().get("compiled"):
            edits={};accepted=[]
            for rule in rules:
                rank=rule["admitted"]
                proposals=list(options(base,rule))
                if not 0<=rank<len(proposals):return base
                gain,kind,delta=proposals[rank]
                if kind!=rule["axis"] or set(edits)&set(delta) or gain<=0:return base
                # This edition is timing only. All sounding pitches are fixed.
                if any(x[2]!=y[2] for x,y in delta.values()):return base
                edits.update(delta)
                accepted.append((rule["ids"][0],kind,rank,len(delta)))
            if not edits:return base
            trial=attempt(edits)
            if trial is None:return base
            for items in accepted:log('accept',*items)
            return trial
        chosen={};issued=base
        for rule in rules:
            for rank,(score,kind,delta) in enumerate(options(base,rule)):
                if set(chosen)&set(delta):break
                changes={**chosen,**delta}
                new=attempt(changes)
                if new is not None:
                    log('accept',rule['ids'][0],kind,rank,len(delta))
                    chosen=changes;issued=new
                    break
        return issued
    return execute
