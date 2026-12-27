"""R048 exposed stream checks. Run with assertions enabled and bytecode writes disabled via -IB."""
from pathlib import Path
from copy import deepcopy
import hashlib, os, sys, json, math
D=Path(__file__).resolve().parent
PANEL=D.parent/'contact/panel.json'
CONFIG={r['id']:r['cfg'] for r in json.loads(PANEL.read_bytes())}
ZIP='051ab49748de66a527aaf1162e97aa9a14fb66d9aa38f7c69987c2abb67bf35c'
def digest(x):return hashlib.sha256(x).hexdigest()

def init(folder):
    global reader,keyaudit,substitution15,strokes24,ledger24,join29
    assert __debug__ and sys.dont_write_bytecode
    for k in 'OPENBLAS_NUM_THREADS OMP_NUM_THREADS MKL_NUM_THREADS VECLIB_MAXIMUM_THREADS'.split():os.environ[k]='1'
    path=Path(folder).resolve()
    archive=digest(path.with_suffix('.zip').read_bytes())
    if path.name=='player-0a2d2d20a6ae':assert archive==ZIP
    doc=json.loads((path/'r048/manifest.json').read_bytes())
    assert digest(json.dumps(doc['files'],sort_keys=True).encode())==doc['sha256']
    assert path.name=='player-'+doc['sha256'][:12]
    for name,h in doc['files'].items():assert digest((path/name).read_bytes())==h
    os.chdir(path)
    sys.path.insert(0,str(path))
    import reader,keyaudit,substitution15
    from r024 import ledger24
    from r024.strokes import strokes24
    from r029 import join29
    assert Path(reader.__file__).parent==path
    return dict(player=doc['sha256'],archive=archive,panel=digest(PANEL.read_bytes()),script=digest(Path(__file__).read_bytes()))

def scope():
    from r031 import commit31
    from r042 import memory42
    from r043 import rehearse43
    from r044 import back44
    from r046 import lead46
    return (commit31._window.get(),memory42._active.get(),rehearse43.fresh(),back44._active.get(),lead46._retry.get())

def note(r):return tuple(r[k] for k in ('tick','end','pitch','track'))
def physical(rows,tempo):
    raw=sorted(map(note,rows)),tempo,960
    assert keyaudit.scan(*raw)['passed'] and substitution15.verify(*raw,rows)

def heard(p):
    data=reader.verified48(p)
    if 'strokes24' in p:assert strokes24.verify(p)==data
    rows=p['fingering']['assignments']
    notes,tempo,ppq=keyaudit.decode(data)
    assert notes==sorted(map(note,rows)) and ppq==960
    assert notes==sorted((round(960*r['on']),round(960*r['end']),r['m'],
                          0 if r['bass'] else 2 if r['hand']=='R' else 1) for r in p['actions'])
    physical(rows,tempo)
    join29.complete(p,join29.sevenths(p,None),rows)
    return digest(data),tempo

def selected(p,i,edit):
    start=round(960*p['bass'][i][1])
    end=round(960*p['bass'][i+1][1])
    changed='strokes24' in p and p['strokes24']['status']=='explicit'
    result=[]
    for r in p['fingering']['assignments']:
        a,b,m,t=note(r)
        if edit=='silence' and start<=a<end:continue
        if edit=='earlier' and a<start:continue
        if edit=='carry' and t==2 and a<start<b:continue
        if edit=='late' and t==2 and start<a<end and changed:continue
        result.append(r)
    return result

def project(p,i,edit):
    clock=keyaudit.clock(keyaudit.decode(reader.verified48(p))[1])
    return [[r['pitch'],clock(r['tick'])/960000000,clock(r['end'])/960000000,84]
            for r in selected(p,i,edit)]

def history(p,b,n,prior):
    # Read time from the actual retained MIDI tempo table and group on bass intervals.
    # No call to remember(), observe(), activity(), or commit().
    ph=b['physical']
    rows=ph['rows']
    clock=keyaudit.clock(ph['tempo'])
    meter='/'.join(map(str,p['time_signature'])) if p.get('time_signature') else str(p['meter'])
    bar,unit=map(int,meter.split('/')) if '/' in meter else (int(meter),4)
    beats=[round(t*960) for m,t,*_ in p['bass'][:n]]+[ph['cut']]
    result=list(prior['body']['history30']) if prior else []
    for j,(a,z) in enumerate(zip(beats,beats[1:])):
        bass=p['bass'][j][0]
        ss=[s for s in p['structure'] if s['event']==j]
        if len(ss)!=1 or ss[0]['part'] or not any(r['track']==0 and r['tick']==a and r['pitch']==bass for r in rows):
            result.append(None)
            continue
        s,=ss
        duration=(clock(z)-clock(a))/960000
        active=any(r['track']==2 and r['pitch']>=max(48,bass+4) and
          max(145,.20*duration)<=(clock(r['tick'])-clock(a))/960000<.8*duration for r in rows)
        down=lambda v:int(abs(v-round(v))<1e-7)
        x=[active-.5,min(3,max(-3,math.log2(s['d']))),down(s['beat']*unit/4/bar),
           down(s['beat']*unit/4),math.log2(duration/(1000*s['d']))]
        if 0<abs(x[4])<.0001:x[4]=repr(x[4])
        result.append(dict(written=[meter]+[s[k] for k in 'local b bass text sig d beat role pcs must'.split()],x=x))
    result=json.loads(ledger24.canonical(result[-16:]))
    assert result==b['history30'],(result,b['history30'])
    return result

def shifted(row,delta):
    new=deepcopy(row)
    new['tick']+=delta
    new['end']+=delta
    if 'transfer' in new:
        for k in ('start','end'):new['transfer'][k]+=delta
    return new

def token(p,i,edit,request,tempo):
    trace=p['round024']
    log=trace['join29']
    keep=request.get('keep')
    prior=request.get('after')
    t=log['after']
    b=t['body']
    assert b['starts']==[0] and b['closed']==(keep is None) and b['stages']==1+bool(prior)
    assert t['digest']==ledger24.fingerprint(b) and log['source']==trace['sha256']
    assert log['before']==(prior and prior['digest']) and log['keep']==keep
    ph=b['physical']
    rows=ph['rows']
    clock=keyaudit.clock(tempo)
    cut=round(960*(p['bass'][keep][1] if keep else p['length']))
    expected=sorted((a,min(z,cut),m,t) for a,z,m,t in map(note,selected(p,i,edit))
                    if not keep or clock(cut)-clock(a)>9600000)
    assert sorted(map(note,rows))==expected and len(rows)==log['notes']
    assert ph['cut']==cut and ph['tempo']==[[a,u] for a,u in tempo if a<cut]
    physical(rows,ph['tempo'])
    n=keep or len(p['bass'])
    start=round(960*max(s['t'] for s in p['structure'] if s['event']==n-1))
    t120=clock(start)+120*960000
    assert b['last']['posture']==sorted(r['pitch'] for r in rows if r['track']==2
        and clock(r['tick'])<=t120<clock(r['end']))
    if prior:
        old=prior['body']['physical']
        gap=log['pause_ms']
        offset=old['cut']+gap
        times=old['tempo']+([[old['cut'],960000]] if gap else [])+[[a+offset,u] for a,u in ph['tempo']]
        physical(old['rows']+[shifted(r,offset) for r in rows],times)
    history(p,b,n,prior)
    return b

def region(rows,a,z):
    outside=sorted(ledger24.canonical(r) for r in rows if r['track']==0 or not a<=r['tick']<z)
    inside=sorted(ledger24.canonical(r) for r in rows if r['track']!=0 and a<=r['tick']<z)
    return outside,inside

def packet(p):return p['round024']['join29']['after']

def pair(test,request=None,edit=None):
    k,mode,i=test
    ask={} if request is None else dict(continuation=request)
    if edit:ask['projection']=lambda p:project(p,i,edit)
    before=deepcopy(request)
    p=reader.chains(**CONFIG[k],**ask)
    q=reader.chains(**CONFIG[k],stroke={'mode':mode,'event':i},**ask)
    assert before==request and scope()==((None,None),None,False,None,False)
    base,tempo=heard(p)
    result,tt=heard(q)
    log=q['strokes24']
    assert log['reference']==base and log['source_evidence']==p['round024']['evidence'] and tempo==tt
    for key in ('bass','key','registration','seed','trajectory'):assert p[key]==q[key],key
    a,z=[round(960*x[1]) for x in p['bass'][i:i+2]]
    po,pn=region(p['fingering']['assignments'],a,z)
    qo,qn=region(q['fingering']['assignments'],a,z)
    assert po==qo
    status=log['status']
    r=dict(target=[k,mode,i],keep=(request or {}).get('keep'),continuation=request is not None,
           prior=bool((request or {}).get('after')),projection=edit,status=status,base=base,midi=result)
    if status=='explicit':
        assert pn!=qn and base!=result and log['change']['event']==i
        r['incoming_holds']=sum(n['track']==2 and n['tick']<a<n['end'] for n in q['fingering']['assignments'])
        if mode=='held_up':assert r['incoming_holds']
    else:
        assert status=='declined' and base==result and p['actions']==q['actions'] and p['fingering']==q['fingering']
        r['reason']=log['declines'][0]['reason']
    if request is not None:
        u,v=[token(s,i,edit,request,tempo) for s in (p,q)]
        x,y=[s['round024']['join29'] for s in (p,q)]
        assert all(x[key]==y[key] for key in ('edits','before','keep','pause_ms','resolved'))
        assert all(u[key]==v[key] for key in ('starts','stages','instrument','owed','closed'))
        old,now=[region(b['physical']['rows'],a,z) for b in (u,v)]
        assert old[0]==now[0]
        if status=='explicit':assert old[1]==pn and now[1]==qn
        else:assert packet(p)==packet(q)
        hm=[j for j,(old,new) in enumerate(zip(u['history30'],v['history30'],strict=True)) if old!=new]
        count=request.get('keep') or len(p['bass'])
        pos=len(u['history30'])-count+i
        assert not hm or hm==[pos]
        r.update(history_delta=hm,history_length=len(v['history30']),prior_observations=len(v['history30'])-count if count<16 else 0,
                 posture_change=u['last']['posture']!=v['last']['posture'],pause=y['pause_ms'],finger_edits=y['edits'])
    print(k,mode,i,r['keep'],r['prior'],edit,status,r.get('reason',r.get('history_delta','')),flush=True)
    return r,q

FRESH=('r030-2-arc','crush',1)
HELD=('r030-67-rise','held_up',1)
QUICK=('r024-quick-organ','held_up',3)
class Cancelled(Exception):
    pass

def isolation(short,inner):
    clean=scope()
    assert clean==((None,None),None,False,None,False)
    k,mode,i=FRESH
    outer=dict(CONFIG[k],stroke=dict(mode=mode,event=i),continuation={'keep':2})
    expected=deepcopy(short)
    def match(a,b):
        assert a['actions']==b['actions'] and a['fingering']==b['fingering']
        assert a['round024']['evidence']==b['round024']['evidence']
        assert heard(a)==heard(b)
    probes={}
    for action in ('nested','cancel'):
        seen=[]
        def enter(p):
            status=p.get('strokes24',{}).get('status','plain')
            seen.append(status)
            if status=='explicit':
                inside=scope()
                assert inside[0]==(2,enter)
                if action=='cancel':raise Cancelled
                h,m,event=QUICK
                q=reader.chains(**CONFIG[h],stroke=dict(mode=m,event=event))
                # A leaked outer keep=2 would treat event 3 as preview.
                match(q,inner)
                assert scope()==inside
            return project(p,i,None)
        try:reply=reader.chains(**outer,projection=enter)
        except Cancelled:assert action=='cancel'
        else:
            assert action=='nested' and packet(reply)==packet(expected)
            assert heard(reply)==heard(expected)
        assert seen.count('explicit')==1 and scope()==clean
        probes[action]=seen
        match(reader.chains(**outer),expected)
    def reject(name,f):
        try:f()
        except ValueError as e:probes[name]=str(e)[:120]
        else:raise AssertionError(name)
        assert scope()==clean
    damaged=deepcopy(short)
    packet(damaged)['body']['history30'][1]['x'][0]*=-1
    reject('history',lambda:reader.verified48(damaged))
    reject('after',lambda:reader.chains(**CONFIG[k],continuation={'after':packet(damaged)}))
    damaged=deepcopy(short)
    damaged['round024']['strokes24']['change']['cut']+=1
    reject('stroke',lambda:reader.verified48(damaged))
    damaged=deepcopy(short)
    damaged['strokes24']=dict(damaged['strokes24'],status='off')
    reject('alias',lambda:strokes24.verify(damaged))
    reject('invalid_event',lambda:reader.chains(**dict(outer,stroke=dict(mode=mode,event=True))))
    match(reader.chains(**outer),expected)
    match(short,expected)
    return probes

def main():
    report=init(sys.argv[1])
    results=report['pairs']=[]
    def run(test,request=None,edit=None,expect=True):
        result,q=pair(test,request,edit)
        results.append(result)
        assert result['status']==('explicit' if expect else 'declined')
        if request is not None:
            assert bool(result['history_delta'])==expect
        return q
    for fixture in (FRESH,HELD,QUICK,('r046-44','held_up',18),('r046-47','crush',17)):
        q=run(fixture)
        z=run(fixture,{})
        assert heard(q)==heard(z) and q['fingering']==z['fingering']
        if fixture==QUICK:inner=q
        if fixture[0].startswith('r046'):continue
        i=fixture[-1]
        run(fixture,{'keep':i},expect=False)
        prefix=run(fixture,{'keep':i+1},expect=fixture!=HELD)
        if fixture==FRESH:short=prefix
        run(fixture,{'after':packet(prefix)},expect=fixture!=QUICK)
        run(fixture,{},'identity')
        run(fixture,{},'silence',False)
        run(fixture,{},'late',False)
        run(fixture,{},'earlier',fixture==FRESH)
        if fixture!=FRESH:run(fixture,{},'carry',False)
    report['isolation']=isolation(short,inner)
    print(report['isolation'])
    (D/(report['player'][:12]+'.json')).write_text(json.dumps(report,indent=1)+'\n')

if __name__=='__main__':main()
