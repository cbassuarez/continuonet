"""R052 handoff compatibility, translated and untrusted protocol cases."""
from pathlib import Path
import os,sys,json
from copy import deepcopy
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
import archive51 as old
from archive51 import g,LOCAL
ZIP={'1b2a8b9c5ff3':'d55947013383656b8ec7a313bf415c9368e129406f836074bf081ef2af088cbf'}
def load(path):
    global reader,ledger24
    report=json.loads((D/'legacy.json').read_bytes())
    assert report['script']==g.sha(Path(old.__file__)) and report['archive']==g.ZIP['1a7ca55fea43']
    assert g.sha(LOCAL/'tokens.json')==report['hand_file']
    tokens=json.loads((LOCAL/'tokens.json').read_bytes())
    assert __debug__ and sys.dont_write_bytecode
    path=Path(path).resolve()
    name=path.name.split('-')[-1]
    archive=g.sha(path.with_suffix('.zip'))
    if name in ZIP:assert archive==ZIP[name]
    doc=json.loads((path/'r052/manifest.json').read_bytes())
    assert g.proof.sha(json.dumps(doc['files'],sort_keys=True).encode())==doc['sha256'] and doc['sha256'][:12]==name
    for k,v in doc['files'].items():assert g.sha(path/k)==v
    assert g.sha(path/'r027/state.bin')==g.sha(old.R51/'r027/state.bin')
    os.chdir(path)
    sys.path.insert(0,str(path))
    import reader,keyaudit
    from r024 import ledger24
    from r024.strokes import strokes24
    from r042 import memory42
    from r051 import ground51
    assert all(ledger24.fingerprint(t['body'])==t['digest']==report['sources'][k]['token'] for k,t in tokens.items())
    for m in (reader,keyaudit,ledger24,strokes24,memory42,ground51):
        setattr(g,m.__name__.split('.')[-1],m)
    assert Path(reader.__file__).parent==path
    return dict(player=doc['sha256'],archive=archive,legacy=g.sha(D/'legacy.json'),
                script=g.sha(Path(__file__)),plan=g.sha(D/'PLAN.md')),tokens,report

def parity(a,b):
    left,right=old.snapshot(a),old.snapshot(b)
    assert dict(left,gesture=right['gesture'])==right
    assert a['round024']['join29']==b['round024']['join29']
    assert reader.verified52(a)==reader.verified52(b)
    assert a['fingering']==b['fingering'] and a['actions']==b['actions']

def witness(a,b,event,auto=True):
    # Compare complete contact records including transfers, twice. The stored hand may be clipped.
    log=b['strokes24']
    assert log.get('automatic52',False)==auto and log['change']['event']==event and log['mode']=='rise'
    assert log['reference']==a['round024']['sha256']!=log['sha256']
    for key in ('trajectory','bass','seed','registration','time_signature','structure'):
        assert a.get(key)==b.get(key),key
    clock=g.proof.clock
    assert a['round024'].get('memory42')==b['round024'].get('memory42')
    lo,hi=[round(960*r[1]) for r in a['bass'][event:event+2]]
    def contacts(rows,other,tempo,origin):
        def token(r):return ledger24.canonical({k:v for k,v in r.items() if k!='tick'})
        def inspect(rows):
            x,y=[],[]
            for r in rows:
                if r['track']==2 and lo<=r['tick']-origin<hi:
                    x.append((r['pitch'],r['tick'],token(r)))
                else:y.append(ledger24.canonical(r))
            return sorted(x), sorted(y)
        x,X=inspect(rows)
        y,Y=inspect(other)
        assert X==Y and len(x)==len(y)==3 and x[0]==y[0] and x!=y
        assert [r[2] for r in x]==[r[2] for r in y]
        assert all(r[0][1]<r[1][1]<r[2][1] for r in (x,y))
        return [[round((clock(tempo,v[1])-clock(tempo,u[1]))/960000,3)
                 for u,v in zip(r,r[1:])] for r in (x,y)]
    ra,rb=(g.keyaudit.decode(reader.verified52(p)) for p in (a,b))
    assert ra[1:]==rb[1:]
    gaps=contacts(a['fingering']['assignments'],b['fingering']['assignments'],ra[1],0)
    assert all(abs(x-y)<.003 for x,y in zip(gaps[1],log['change']['observed']['gaps_ms']))
    tx,ty=(p['round024']['join29'] for p in (a,b))
    assert tx['source']==log['reference'] and ty['source']==log['sha256']
    assert dict(tx,after=ty['after'],source=ty['source'])==ty
    aa,bb=(r['after']['body'] for r in (tx,ty))
    if auto:assert aa['history30']==bb['history30']
    assert dict(aa,last=bb['last'],physical=bb['physical'],history30=bb['history30'])==bb
    assert dict(aa['last'],posture=bb['last']['posture'])==bb['last']
    x,y=aa['physical'],bb['physical']
    assert dict(x,rows=y['rows'])==y
    origin=aa['starts'][-1]
    assert gaps==contacts(x['rows'],y['rows'],x['tempo'],origin)
    keep=tx['keep'] or len(a['bass'])
    end=[s for s in a['structure'] if s['event']<keep][-1]
    sample=clock(x['tempo'],origin+round(960*end['t']))+120*960000
    posture=[]
    for body in (aa,bb):
        pitches=sorted(r['pitch'] for r in body['physical']['rows'] if r['track']==2 and
            clock(x['tempo'],r['tick'])<=sample<clock(x['tempo'],r['end']))
        assert body['last']['posture']==pitches
        posture.append(len(pitches))
    return dict(event=event,gaps_ms=gaps,sounding_120ms=posture,token=ty['after']['digest'],
                history_equal=aa['history30']==bb['history30'])

def legacy(out,tokens,report):
    log=out['legacy_replay']={}
    cases=[(k,'',c,t,o) for k,c,t,_,o in old.sources()]+list(old.tests())
    for name,label,cfg,keep,opts in cases:
        h=tokens[name] if label else None
        key=name+'-'+label if label else name
        ref=report['tests' if label else 'sources'][key]
        p=old.play(cfg,keep,h,**opts)
        if key in ('four','four-continued'):
            base=old.play(cfg,keep,h,stroke={'mode':'off'})
            row=witness(base,p,1)
            if not label:assert g.after(base)==tokens[name] and row['sounding_120ms']==[3,2]
            assert dict(old.snapshot(base),gesture=ref['gesture'])==ref
        else:
            snap=old.snapshot(p)
            assert snap==ref,(key,[k for k in ref if ref[k]!=snap[k]])
            if not label:assert g.after(p)==tokens[name]
            row=dict(token=snap['token'],gesture=snap['gesture'])
        log[key]=dict(issued=not label,**row)
    print('R051 hands and continuations replayed',len(log),flush=True)

def failures(out,tokens):
    original=deepcopy(tokens)
    t=tokens['six']
    g.malformed(out,t,False)
    typed=out['typed']=g.typing(t)
    assert set(typed.values())=={'Malformed written return'},typed
    matrix=out['request_validation']={}
    for name,token in [('width',t),('no_width',tokens['four'])]:
        for mode,opts in [('tiny',{}),('ordinary',{}),('study',{'study':dict(mode='reference')}),
                ('opening',{'opening':dict(mode='trace')}),('bypass',{'anticipate':False}),
                ('projection',{'projection':g.proof.projection(4)}),
                ('explicit',{'stroke':dict(mode='rise',event=1)})]:
            u=deepcopy(token)
            before=u['body']['history30'][1]['written']
            assert before[1]==1 and type(before[1]) is int
            before[1]=True
            u['digest']=ledger24.fingerprint(u['body'])
            key=name+'_'+mode
            saved=deepcopy(u)
            kw=dict(old.six if name=='width' else old.arc)
            try:reader.chains(**kw,continuation=dict(keep=1 if mode=='tiny' else 3,after=u),**opts)
            except ValueError as exc:matrix[key]=str(exc)[:140]
            else:raise AssertionError('Malformed Boolean index passed '+key)
            assert u==saved
            g.fresh()
    assert set(matrix.values())=={'Malformed written return'}
    assert tokens==original
    print('Boundary and local ordinal probes',len(out['invalid']),len(typed),len(matrix),flush=True)

def timing(out,tokens):
    panel=old.PRE/'round030/cues/frozen.json'
    cases=json.loads(panel.read_bytes())['cases']
    log=out['timing']={}
    out['cues']=g.sha(panel)
    for index,j in ((0,1),(16,0),(38,1),(32,0),(78,0)):
        cfg=cases[index]['cfg']
        off=old.play(cfg,None,stroke=dict(mode='off'))
        p=old.play(cfg,None)
        study=old.play(cfg,None,stroke=dict(mode='rise',event=j))
        if index in (0,16,38):
            row=witness(off,p,j)
            parity(p,study)
            assert 'automatic52' not in study['strokes24']
            assert reader.verified52(reader.chains(**cfg))==reader.verified52(p)
        else:
            parity(off,p)
            assert 'strokes24' not in p
            if index==78:
                # A physically playable trial can still erase or add an observation.
                row=witness(off,study,j,False)
                assert not row['history_equal']
                row['explicit_token']=row.pop('token')
                x,y=(g.after(q)['body']['history30'] for q in (off,study))
                assert x[1:]==y[1:] and x[0]['x'][1:]==y[0]['x'][1:] and x[0]['written']==y[0]['written']
                row['activity']=[r[0]['x'][0] for r in (x,y)]
            else:
                parity(off,study)
                assert study['strokes24']['status']=='declined'
                row={'reason':study['strokes24']['declines'][0]['reason']}
        row['token']=g.after(p)['digest']
        row['automatic']='automatic52' in p.get('strokes24',{})
        log['30-'+str(index)]=row
        print('exposed',index,row,flush=True)
    for name,keep,kw in [('preview',1,{}),('edit',2,{'projection':g.proof.projection(4)}),
            ('rest',2,{'projection':g.proof.projection(1)}),('zero',2,{'florid':0}),
            ('organ',2,{'instrument':'organ'})]:
        cfg=dict(old.arc,**kw)
        extra=dict(projection=cfg.pop('projection')) if 'projection' in cfg else {}
        p=old.play(cfg,keep,**extra)
        off=old.play(cfg,keep,stroke=dict(mode='off'),**extra)
        parity(off,p)
        assert 'strokes24' not in p
        if name=='rest':assert g.after(p)['body']['history30'][1] is None
        log[name]={'untreated':g.after(p)['digest']}
    # Keep a very short next call. The handover must include the joined past verbatim.
    p=old.play(old.arc,2)
    hand=json.loads(json.dumps(g.after(p)))
    child=old.play(old.arc,1,hand)
    assert len(g.after(child)['body']['starts'])==2
    assert g.after(child)['body']['history30'][:2]==hand['body']['history30']
    assert child['round024']['join29']['before']==hand['digest']
    log['short_commit']=dict(token=g.after(child)['digest'],pause_ms=child['round024']['join29']['pause_ms'])
    for label,opts in [('ordinary',{}),('rise',dict(stroke=dict(mode='rise',event=1))),
                        ('reference',dict(study=dict(mode='reference')))]:
        follow=old.play(old.arc,None,hand,**opts)
        assert g.after(follow)['body']['history30'][:2]==hand['body']['history30']
        log['after_new_'+label]=dict(token=g.after(follow)['digest'])
    assert log['after_new_ordinary']==log['after_new_rise']
    assert out['legacy_replay']['four-continued']['token']==log['after_new_ordinary']['token']
    # Reread the original older hand after successful and refused offers.
    repeat=old.play(old.arc,None,tokens['four'])
    assert out['legacy_replay']['four-continued']['token']==g.after(repeat)['digest']
    g.fresh()

def main(path):
    out,tokens,reference=load(path)
    failures(out,tokens)
    legacy(out,tokens,reference)
    timing(out,tokens)
    (D/(out['player'][:12]+'.json')).write_text(json.dumps(out,indent=1)+'\n')
if __name__=='__main__':main(sys.argv[1])
