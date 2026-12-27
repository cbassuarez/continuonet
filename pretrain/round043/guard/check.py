"""Installed-player audit. All local source performances are exposed diagnostics."""
import json,sys,os
from copy import deepcopy
from pathlib import Path
from hashlib import sha256

ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
LOCAL=ROOT/'local/round043/guard'
Q=ROOT/'pretrain/round042'
R042=ROOT/'local/round042/player-9dbbd899f0ff'
SOURCE=ROOT/'local/round042/takes-player-9dbbd899f0ff/source.json'
PINS={Q/'panel.py':'50a15e2efd00ef2cdf6bbde3545ed17b26129a484a4f0fde95e0d1fabc885df3',
      Q/'faults.json':'c4a6f7cf5d58686eb584c7574a4bc3892ea7244ec6a866b2f1f1dafe0fbf1114',
      Q/'transfer/panel.json':'9abbb7ebe0127f09e17fd337a5597737434190f4c1b24f427b73898e99de0121',
      Q/'takes.json':'9338403d1a75940399a80b939027b83608351ab689ad61becc09724b6e93f911',
      Q/'guard/proof.py':'42308bba654b0831876cc0c7234fb7c2bc22431b9b3049976b81e8eb3cbd8226',
      SOURCE:'9811eb8d2e22c5aa5a8f6e203c842224e0cc9f0e4ae5b2f4c7e7473b143ef1b7'}
def sha(b):return sha256(b).hexdigest()
for path,pin in PINS.items():assert sha(path.read_bytes())==pin
sys.path.extend([str(Q/'guard'),str(Q)])
import panel,proof
def load(p):return json.loads(p.read_bytes())

FAULTS={x['seed']:x for x in load(Q/'faults.json')}
CASES={c['seed']:c for i,c in panel.cases()}
PUBLIC=load(SOURCE)['takes']
MEMORY=load(Q/'takes.json')['cases']
REFERENCE=LOCAL/'baseline.json'


def enter(player):
    assert __debug__ and sys.dont_write_bytecode
    player=Path(player).resolve()
    tag='r042' if player==R042 else 'r043'
    m=load(player/tag/'manifest.json')
    assert m['sha256']==sha(json.dumps(m['files'],sort_keys=True).encode())
    for name,pin in m['files'].items():assert sha((player/name).read_bytes())==pin
    assert (player/'r027/state.bin').read_bytes()==(R042/'r027/state.bin').read_bytes()
    os.chdir(player)
    sys.path.insert(0,str(player))
    import reader
    assert Path(reader.__file__).parent==player
    return m['sha256']


def cases():
    for i in FAULTS:
        yield f'fault-{i}',[CASES[i]]
        yield f'empty-{i}',[dict(CASES[i],continuation={})]
    for i in [420100,420101,420131,420200,420201,420230,420231]:
        yield f'prior-{i}',[CASES[i]]
    for title,opts in dict(study=dict(study={'mode':'cadence'}),reference=dict(study={'mode':'reference'}),
            answer=dict(answer=7),clauses=dict(clauses=[8]),breath=dict(breath=True),off=dict(anticipate=False),
            echo=dict(repeat={'event':11,'lag':8,'hide':True}),opening=dict(opening={}),upper=dict(upper='meter'),
            remember=dict(remember={'event':11,'lag':8,'hide':True}),pince=dict(pince={'event':1}),
            stroke=dict(stroke={'event':1,'mode':'held_up'}),omitted=dict(rh_options={'omit':[1]}),
            preview=dict(continuation={'keep':6}),cut=dict(continuation={'keep':8}),
            split=dict(continuation={'keep':7}),
            rest=dict(continuation={},projection=proof.projection(1)),
            removed=dict(continuation={},projection=proof.projection(6))).items():
        yield 'option-'+title,[dict(CASES[420103],**opts)]
    pairs=load(Q/'transfer/panel.json')
    for i in [32,35,39,41,72,80]:
        a,b=pairs[i]['jobs']
        yield 'stream-'+str(i),[dict(a,continuation={'keep':pairs[i]['width']}),dict(b,continuation={})]
    for name,p in PUBLIC.items():
        if 'requests' in p:yield name,p['requests']
    cfg=PUBLIC['return-r042-steps']['config']
    yield 'return-r042-steps',[cfg]
    yield 'plain-r042-steps',[dict(cfg,repeat=dict(lag=8,event=11,hide=True))]


def independence(p,v):
    """Recover the two directed motions from the written bass, never from a reported fault list."""
    out={}
    for i,s in enumerate(p['structure'][:-1]):
        if set(s['degrees'])!={7,6,3}:continue
        d=p['structure'][i+1]
        if set(d['degrees'])!={8,5,3} or s['b']-d['b']!=1:continue
        lo,at,stop=[round(t*960) for t in (s['t'],d['t'],d['t']+d['d'])]
        root=d['b']%12
        third=(d['degrees'][3]-root)%12
        assert third in (3,4)
        wanted={0:0,5:third-5,10:-3}
        a,b=map(tuple,(s['voicing'],d['voicing']))
        ranks=[wanted.get((x-root)%12)==y-x for x,y in zip(a,b,strict=True)]
        notes=v['notes']
        def coverage(m,t,u):
            return sum(max(0,min(y,u)-max(x,t)) for x,y,n,h in notes if h==2 and m==n)
        held=[k for k,(x,y) in enumerate(zip(a,b)) if x==y and x%12==root and
              any(h==2 and m==x and t<at<u for t,u,m,h in notes)]
        moving=[k for k,(x,y) in enumerate(zip(a,b)) if x!=y and
                coverage(x,lo,at)*5>=at-lo and coverage(y,at,stop)*5>=stop-at]
        bass=all(any(h==0 and t==stamp and m==pitch for t,u,m,h in notes)
                 for stamp,pitch in [(lo,s['b']),(at,d['b'])])
        ok=len(a)==len(b)==3 and {((m-root)%12) for m in a}==set(wanted) and all(ranks) and len(held)==1 and len(moving)==2 and bass
        out[str(i)]=dict(third=third,held=held,moving=moving,ranks=ranks,bass=bass,ok=ok)
    return out


def append(seq,v):
    """Restore absolute chronology despite token pruning, including all old transfers."""
    import keyaudit,substitution15
    j=v['trace']
    token=j['after']['body']
    orig=token['starts'][-1]
    p=token['physical']
    t=seq['cut']+j['pause_ms'] if seq else 0
    if not seq:seq=dict(rows=[],tempo=[],cut=0)
    elif j['pause_ms']:seq['tempo'].append([seq['cut'],960000])
    for row in p['rows']:
        if row['tick']<orig:continue
        x=deepcopy(row)
        for k in ('tick','end'):x[k]+=t-orig
        if 'transfer' in x:
            for k in ('start','end'):x['transfer'][k]+=t-orig
        seq['rows'].append(x)
    seq['tempo'].extend([a+t-orig,u] for a,u in p['tempo'] if a>=orig)
    seq['cut']=p['cut']+t-orig
    keys=sorted(map(proof.note,seq['rows']))
    assert keyaudit.scan(keys,seq['tempo'],960)['passed']
    assert substitution15.verify(keys,seq['tempo'],960,seq['rows'])
    return seq


def snap(p,v):
    from r024.ledger24 import fingerprint as fp
    from r029 import join29
    tr=p['round024']
    j=v['trace']
    req=join29.sevenths(p,None)
    failures=[]
    for i,r in req.items():
        try:join29.complete(p,{i:r},v['assignments'])
        except ValueError as exc:failures.append([i,str(exc)])
    if j:
        orig=j['after']['body']['starts'][-1]
        rows=[dict(n,tick=n['tick']-orig,end=n['end']-orig) for n in v['physical']['rows'] if n['tick']>=orig]
        owed=join29.sounding(p,join29.sevenths(p,j['keep']),rows)
        join29.complete(p,owed,rows)
    return dict(midi=tr['sha256'],physical=fp(v['physical']),hands=fp(v['assignments']),tempo=fp(v['tempo']),
        keys=fp(v['notes']),lower=fp([x for x in v['assignments'] if x['track']!=2]),
        action=fp(p['actions']),structure=fp(p['structure']),registration=fp(p['registration']),
        score=fp({k:p.get(k) for k in ('bass','key','meter','seed','instrument','time_signature','expanded')}),
        counterpoint=fp(p['counterpoint']),cadences=fp(p['cadential']),omit=tr['omit'],style=tr['style'],
        memory=fp(tr.get('memory42')),decision=tr.get('memory42',{}).get('status'),
        join=fp(j),mode=j and j['mode'],pause=j and j['pause_ms'],resolved=len(j['resolved']) if j else 0,
        token=j and j['after']['digest'],retained=len(owed) if j else 0,
        ground=tr.get('ground28',{}).get('selected'),required=sorted(req),
        failures=failures,actual=independence(p,v),notes=len(v['notes']),total=v['total'])


def chain(name,configs):
    import reader
    from r024.ledger24 import fingerprint
    token=seq=None
    output=[]
    for step,cfg in enumerate(configs):
        try:p,v=proof.request(cfg,token)
        except ValueError as exc:
            output.append(dict(declined=type(exc).__name__,reason=str(exc)[:220]))
            break
        row=snap(p,v)
        if v['trace']:
            seq=append(seq,v)
            row['timeline']=fingerprint(seq)
            token=proof.serial(v['trace']['after'])
            if name in PUBLIC:
                seg=PUBLIC[name]['parts'][step]
                assert row['midi']==seg['source'] and row['token']==seg['hand']
        output.append(row)
    if name in PUBLIC:
        assert len(configs)==len(output) and 'declined' not in row
        if 'requests' in PUBLIC[name]:
            a,b=map(lambda r:round(r[1]*960),p['bass'][1:3])
            upper=[m for t,u,m,h in v['notes'] if h==2 and a<=t<b]
            assert upper==MEMORY[name]['upper']
            row['target']=fingerprint(upper)
        else:assert row['midi']==MEMORY[name]['sha256']
    return output


def capture(path):
    seal=enter(path)
    rows={}
    for name,cfg in cases():
        results=chain(name,cfg)
        last=results[-1]
        print(name,last.get('midi','')[:10],last.get('mode'),last.get('ground'),last.get('failures'),last.get('reason',''),flush=True)
        rows[name]=results
        temp=dict(seal=seal,script=sha(Path(__file__).read_bytes()),rows=rows)
        (LOCAL/(seal[:12]+'.json')).write_text(json.dumps(temp,indent=1)+'\n')
    if seal.startswith('9dbbd899f0ff'):
        for i,h in FAULTS.items():
            assert rows[f'fault-{i}'][0]['midi']==h['original']
            assert rows[f'empty-{i}'][0]['midi']==h['transport']
        REFERENCE.write_text(json.dumps(temp,indent=1)+'\n')


if __name__=='__main__':
    LOCAL.mkdir(exist_ok=True,parents=True)
    capture(R042 if sys.argv[1]=='reference' else sys.argv[1])
