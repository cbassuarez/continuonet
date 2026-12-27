"""One sealed process per run. Only exposed diagnostics and original exercise variants."""
import sys,os,json,hashlib
from copy import deepcopy
from pathlib import Path
D=Path(__file__).resolve().parent
PRE=D.parents[1]
sys.path.insert(0,str(PRE/'round042/guard'))
import proof
ZIP={'425f2d658c6e':'d9a56853bbf90b5f7bf7e6b052786b097663735c14e7ed5e9a89753f39681fd5',
     '1a7ca55fea43':'d94ec6fc4371d3237cf9d22108861b58743d94188c12ea4fbb020bec197bed80'}
PANEL=PRE/'round048/contact/panel.json'
CUES=PRE/'round042/cues.json'
cfgs=json.loads(PANEL.read_bytes())
six=dict(cfgs[38]['cfg'],text='C3 D3 F3 E3:6 | G2*2 A2*2',meter='2/2',finish='C3*4',
         seed=30102,passes=1,instrument='harpsichord')
seven=dict(cfgs[4]['cfg'],passes=1)
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def init(arg):
    global reader,keyaudit,memory42,ground51,ledger24,strokes24
    assert __debug__ and sys.dont_write_bytecode
    path=Path(arg).resolve()
    archive=sha(path.with_suffix('.zip'))
    doc=json.loads((path/'r051/manifest.json').read_bytes())
    assert proof.sha(json.dumps(doc['files'],sort_keys=True).encode())==doc['sha256']
    name=doc['sha256'][:12]
    assert path.name=='player-'+name
    if name in ZIP:assert archive==ZIP[name]
    for k,h in doc['files'].items():assert sha(path/k)==h
    assert sha(path/'r027/state.bin')==sha(proof.R041/'r027/state.bin')
    sys.path.insert(0,str(path))
    os.chdir(path)
    import reader,keyaudit
    from r024 import ledger24
    from r024.strokes import strokes24
    from r042 import memory42
    from r051 import ground51
    assert Path(reader.__file__).parent==path
    return dict(sha256=doc['sha256'],zip=archive,checks={p.name:sha(p) for p in
            [Path(__file__),Path(proof.__file__),D/'PLAN.md',CUES,PANEL]},cases={})

def fresh():
    from r031 import commit31
    from r030 import measured30
    from r043 import rehearse43
    from r036 import prepare36
    assert memory42._active.get() is None and commit31._window.get()==(None,None)
    assert measured30._active.get() is None and not rehearse43.fresh() and not prepare36._stream.get()

def after(q):return q['round024']['join29']['after']
def offers(q):return q['round024'].get('memory42',{}).get('offers',[])
def new(q):return [(o['event'],o['lag']) for o in offers(q) if o.get('kind')=='ground51']

def validate(p,prior,keep,projection):
    from r029 import join29
    # Use the earlier physical verifier. Re-sort note tuples after clipping co-released chords.
    state=proof.verify(p,prior,projected=True)
    rows=state['physical']['rows']
    tempo=state['tempo']
    log=state['trace']
    body=after(p)['body']
    assert body['starts']==[0] and log['keep']==keep
    if projection is None:
        cut=state['physical']['cut']
        actual=sorted(map(proof.note,rows))
        expected=sorted((a,min(z,cut),m,t) for a,z,m,t in state['notes'] if
                        keep is None or proof.clock(tempo,cut)-proof.clock(tempo,a)>9600000)
        assert actual==expected
        join29.complete(p,join29.sevenths(p,keep),rows)
    if prior:
        old=prior['body']['physical']
        pause=log['pause_ms']
        start=old['cut']+pause
        joint=old['tempo']+([[old['cut'],960000]] if pause else [])+[[a+start,u] for a,u in state['physical']['tempo']]
        inc=deepcopy(rows)
        for r in inc:
            r['tick']+=start
            r['end']+=start
            if 'transfer' in r:
                for k in ('start','end'):r['transfer'][k]+=start
        combined=old['rows']+inc
        import substitution15
        raw=sorted(map(proof.note,combined)),joint,960
        assert keyaudit.scan(*raw)['passed'] and substitution15.verify(*raw,combined)
    if 'strokes24' in p:assert strokes24.verify(p)==reader.verified51(p)
    observations=state['current']
    for o in offers(p):
        j=o['event']
        assert j<len(observations)
        history=(state['past']+observations[:j])[-16:]
        history=history[1+max((x for x,r in enumerate(history) if r is None),default=-1):]
        assert o['depth']==len(history)>=8 and o['cue']==history[-o['lag']]['x'][0]+.5
        assert abs(proof.score(history)-o['delta'])<1e-10
        assert observations[j]['written']==history[-o['lag']]['written']
        if o.get('kind'):
            n=o['lag']
            start=j-j%n
            if start==0:assert prior and prior['body']['ground51']==n
            previous=(observations[:start] if start else state['past'])[-n:]
            assert len(previous)==n and all(previous)
            assert [r['written'][1] for r in previous]==list(range(n))
            written=[s for s in p['structure'] if start<=s['event']<start+n]
            assert len(written)==n
            for a,b in zip(previous,written,strict=True):
                w=a['written']
                assert w[1:]==[b[k] for k in ('local','b','bass','text','sig','d','beat','role')]+[list(b['pcs']),list(b['must'])]
        else:assert o['lag'] in (8,16)
    return state

def call(out,label,cfg,keep,expect,prior=None,**extra):
    fresh()
    req=dict(cfg,continuation=dict(keep=keep,after=deepcopy(prior)),**extra)
    original=deepcopy(req)
    try:p=reader.chains(**req)
    finally:
        assert req==original
        fresh()
    v=validate(p,prior,keep,extra.get('projection'))
    body=after(p)['body']
    assert body.get('ground51')==expect,(label,body.get('ground51'))
    if expect is None:assert 'ground51' not in body
    trace=p['round024']
    m=trace.get('memory42',{})
    row=dict(keep=keep,width=expect,history=len(body['history30']),missing=sum(x is None for x in body['history30']),
        pause=v['trace']['pause_ms'],keys=len(v['physical']['rows']),midi=trace['sha256'],token=after(p)['digest'],
        status=m.get('status'),offers=[[s['event'],s['lag'],s.get('kind','legacy'),s['depth']] for s in offers(p)],
        stroke=trace.get('strokes24',{}).get('status'))
    assert len(m.get('attempts',[]))<=2
    out['cases'][label]=row
    print(label,expect,row['offers'],row['status'],flush=True)
    return p

def malformed(out,token,old):
    failures=out['invalid']={}
    def expect(name,u,keep,**opts):
        copy=deepcopy(u)
        try:q=reader.chains(**six,continuation=dict(after=u,keep=keep),**opts)
        except ValueError as ex:failures[name]=str(ex)[:100]
        else:
            assert old and not offers(q) and (name.split('-')[0] in ('tiny','bypass','projection') or name=='draw-missing'),name
            assert reader.verified51(q)
            failures[name]='accepted without an offer'
        assert u==copy
        fresh()
    bad=deepcopy(token)
    bad['body']['ground51']=7
    expect('digest',bad,3)
    for value in (True,'6',7,9,8,5,6.):
        u=deepcopy(token)
        u['body']['ground51']=value
        u['digest']=ledger24.fingerprint(u['body'])
        tag=repr(value)
        expect('draw-'+tag,u,3)
        expect('tiny-'+tag,u,1)
        expect('bypass-'+tag,u,3,anticipate=False)
        expect('projection-'+tag,u,3,projection=proof.projection(4))
    for x in ('missing','rest','local','closed'):
        u=deepcopy(token)
        if x=='missing':del u['body']['history30'][0]
        if x=='rest':u['body']['history30'][2]=None
        if x=='local':u['body']['history30'][2]['written'][1]=3
        if x=='closed':u['body']['closed']=True
        u['digest']=ledger24.fingerprint(u['body'])
        expect('draw-'+x,u,3)
    if not old:
        assert len(failures)==33 and sum(v=='Invalid statement boundary' for v in failures.values())==31,failures

def typing(token):
    # A bare boolean is numerically equal to 1 in Python. A JSON exchange
    # can keep it a boolean and must not turn it into a valid ordinal.
    u=deepcopy(token)
    u['body']['history30'][1]['written'][1]=True
    u['digest']=ledger24.fingerprint(u['body'])
    record={}
    for name,options in [('ordinary',{}),('bypass',dict(anticipate=False)),('edited',dict(projection=proof.projection(4)))]:
        try:part=reader.chains(**six,continuation=dict(after=u,keep=1),**options)
        except ValueError as e:record[name]=str(e)[:100]
        else:
            assert name!='ordinary' and not offers(part)
            assert reader.verified51(part)
            assert after(part)['body']['history30'][1]['written'][1] is True
            try:reader.chains(**six,continuation=dict(after=after(part),keep=3))
            except ValueError as e:record[name]='accepted and next ordinary rejected: '+str(e)[:100]
            else:raise AssertionError('malformed ordinal passed ordinary')
        fresh()
    return record


def stop(token):
    # Raise while processing a gated upper decision. Restore the observer in every case.
    class Cancelled(Exception):pass
    mon=sys.monitoring
    tool=5
    code=memory42.gate.__code__
    def fail(code,offset):
        if memory42._active.get() is not None:raise Cancelled
    mon.use_tool_id(tool,'R051 check')
    try:
        mon.register_callback(tool,mon.events.PY_START,fail)
        mon.set_local_events(tool,code,mon.events.PY_START)
        reader.chains(**six,continuation=dict(after=token,keep=3))
    except Cancelled:pass
    else:raise AssertionError('reader interruption not reached')
    finally:
        mon.set_local_events(tool,code,0)
        mon.register_callback(tool,mon.events.PY_START,None)
        mon.free_tool_id(tool)
    fresh()

def run(out):
    first=call(out,'six',six,6,6)
    prior=after(first)
    old=out['sha256'].startswith('425f')
    malformed(out,prior,old)
    out['boolean_local']=typing(prior)
    if old:return
    ref=call(out,'equal',six,3,None,prior)
    assert new(ref)==[(2,6)]
    suffix=dict(six,text=six['text'].replace('A2*2','A2:53*2'))
    distant=call(out,'different_unplayed_suffix',suffix,3,None,prior)
    assert not offers(distant)
    assert distant['voicelines'][2]['draw42']==ref['voicelines'][2]['draw42']
    assert reader.verified51(ref)==reader.verified51(distant) and after(ref)==after(distant)
    assert ref['structure'][5]['text']!=distant['structure'][5]['text']
    opposite=call(out,'different_previous',suffix,6,6)
    assert not new(call(out,'different_previous_return',six,3,None,after(opposite)))
    bare=deepcopy(prior)
    del bare['body']['ground51']
    bare['digest']=ledger24.fingerprint(bare['body'])
    unmarked=call(out,'no_boundary',six,3,None,bare)
    assert not new(unmarked) and ref['fingering']==unmarked['fingering']
    assert not new(call(out,'target_preview',six,2,None,prior))
    stop(prior)
    replay=call(out,'replay_after_cancel',six,3,None,prior)
    assert replay['round024']['evidence']==ref['round024']['evidence']
    assert prior==after(first) and reader.verified51(first)
    out['interruption']='verified cancellation and replay'
    for name,kw,keep in [('partial',dict(text=six['text']+' | C3*4'),6),
                         ('split',dict(text=six['text'].replace('G2*2','G2:54-53*2')),6),
                         ('in_finish',dict(finish='C3 D3 G2*2'),7),('in_second',dict(passes=2),9)]:
        p=call(out,name,dict(six,**kw),keep,None)
        assert not new(call(out,name+'_return',six,3,None,after(p)))
    for upper,name in ((False,'rest'),(True,'bare')):
        p=call(out,name,six,6,6 if upper else None,projection=proof.projection(4,upper=upper))
        assert (after(p)['body']['history30'][4] is None)==(not upper)
        q=call(out,name+'_return',six,3,None,after(p))
        if not upper:assert not new(q)
    p=call(out,'two_complete',dict(six,passes=2),12,6)
    assert new(call(out,'two_return',six,3,None,after(p)))
    p=call(out,'seven',seven,7,7)
    q=call(out,'seven_return',seven,7,7,after(p))
    assert new(q)==[(2,7),(3,7)]
    t=call(out,'seven_third',seven,7,7,after(q))
    assert new(t)==new(q) and len(after(t)['body']['history30'])==16
    carry=cfgs[24]['cfg']
    parts=carry['text'].split(' | ')
    hold_cfg=dict(carry,text=' | '.join(parts[:6]),finish=' | '.join(parts[6:]),passes=1)
    plain=call(out,'carry_plain',hold_cfg,6,6)
    hold=call(out,'carry_last',hold_cfg,6,6,stroke={'mode':'held_up','event':5})
    assert hold['strokes24']['status']=='explicit'
    assert reader.verified51(plain)!=reader.verified51(hold)
    assert hold['strokes24']['change']['event']==5
    call(out,'carry_return',hold_cfg,6,6,after(hold))
    chain=json.loads(CUES.read_bytes())['earlier-8-arc-harpsichord-320060-plain']
    prev=None
    for j,c in enumerate(chain):
        kept=c.pop('continuation')['keep']
        p=call(out,'legacy_'+str(j),c,kept,None,prev)
        prev=after(p)
    assert p['round024']['memory42']['status']=='accepted' and p['round024']['memory42']['lag']==8
    assert not new(p)
    tampered=deepcopy(hold)
    del after(tampered)['body']['ground51']
    try:reader.verified51(tampered)
    except ValueError:out['tamper']='rejected'
    else:raise AssertionError('edited after accepted')

def main(player):
    out=init(player)
    run(out)
    (D/(out['sha256'][:12]+'.json')).write_text(json.dumps(out,indent=1)+'\n')
if __name__=='__main__':main(sys.argv[1])
