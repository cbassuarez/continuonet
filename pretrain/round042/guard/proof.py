"""Reconstruct closed activity and signed recurrent state independently."""
from collections import defaultdict
from copy import deepcopy
from hashlib import sha256
import json,math,os,struct,sys
from pathlib import Path
for name in ('VECLIB_MAXIMUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):
    os.environ[name]='1'
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
LOCAL=ROOT/'local/round042/guard'
R041=ROOT/'local/round041/player-724c04d7e33e'
PINS={'local/round030/takes-player-aaf652a923e2/source.json':'5beca1d750489a5a286fc1f2a781a321f22332d13f85695a540b40f74afc84cb',
      'pretrain/round028/stream/frozen.json':'50a1d5753fc6a758a937ed8f7b81be9e5534d24473ef6b92f23d2aad19daf77e',
      'pretrain/round027/fresh.json':'a25c17abfcb6b142904954a7bfe42c86d8c1872c376287fefb0d2478ca07a029'}


def sha(data):return sha256(data).hexdigest()


def enter(player):
    assert __debug__ and sys.dont_write_bytecode
    player=Path(player).resolve()
    tag='r041' if player==R041 else 'r042'
    manifest=json.loads((player/tag/'manifest.json').read_bytes())
    assert sha(json.dumps(manifest['files'],sort_keys=True).encode())==manifest['sha256']
    for name,pin in manifest['files'].items():assert sha((player/name).read_bytes())==pin
    assert (player/'r027/state.bin').read_bytes()==(R041/'r027/state.bin').read_bytes()
    os.chdir(player)
    sys.path.insert(0,str(player))
    import reader
    assert Path(reader.__file__).parent==player
    return manifest['sha256']


def data(name):
    raw=(ROOT/name).read_bytes()
    assert sha(raw)==PINS[name]
    return json.loads(raw)


def score(observations):
    """Binary64 scale times signed int8, one row-major product per recurrent step."""
    raw=memoryview((R041/'r027/state.bin').read_bytes())
    def load(width):
        nonlocal raw
        fmt=f'<d{width*16}b'
        scale,*tensor=struct.unpack_from(fmt,raw)
        raw=raw[struct.calcsize(fmt):]
        return [v*scale for v in tensor]
    W,G,U,V=load(5),load(5),load(16),load(1)
    assert not raw
    def dot(x,A,j):return sum(v*A[16*k+j] for k,v in enumerate(x))
    state=[0.]*16
    for row in observations:
        if row is None:
            state=[0.]*16
            continue
        x=row['x']
        state=[v+(math.tanh(dot(x,W,j)+dot(state,U,j))-v)/(1+math.exp(1-dot(x,G,j)))
               for j,v in enumerate(state)]
    return sum(h*v for h,v in zip(state,V,strict=True))


def decode(rows):
    xs=deepcopy(rows)
    for r in xs:
        if r is not None:r['x'][-1]=float(r['x'][-1])
    return xs


def clock(tempo,t):
    assert tempo[0][0]==0 and t>=0
    return sum((min(t,tempo[j+1][0] if j+1<len(tempo) else t)-start)*rate
               for j,(start,rate) in enumerate(tempo) if start<t)


def feature_rows(p,keys,tempo,total,origin=0):
    pair=p.get('time_signature')
    meter=f'{pair[0]}/{pair[1]}' if pair else str(p['meter'])
    bar,unit=(float(p['meter']),1) if not pair else (4.*pair[0]/pair[1],4./pair[1])
    by=defaultdict(list)
    for s in p['structure']:by[s['event']].append(s)
    limits=[origin+round(q*960) for m,q,*_ in p['bass']]+[origin+round(p['length']*960)]
    out=[]
    for i in range(total):
        group=by[i]
        start,stop=limits[i:i+2]
        if (len(group)!=1 or group[0]['part'] or
                not any(t==start and m==p['bass'][i][0] and h==0 for t,u,m,h in keys)):
            out.append(None)
            continue
        s=group[0]
        a,b=clock(tempo,start),clock(tempo,stop)
        duration=(b-a)/960000
        assert duration>0
        active=any(h==2 and m>=max(48,s['b']+4) and start<=t<stop and
            max(145.,duration*.2)<=(clock(tempo,t)-a)/960000<duration*.8 for t,u,m,h in keys)
        signature=[meter,int(s['local']),int(s['b']),str(s['bass']),str(s['text']),int(s['sig']),
                   float(s['d']),float(s['beat']),s['role'],list(s['pcs']),list(s['must'])]
        def on(pulse):return float(abs(s['beat']/pulse-round(s['beat']/pulse))<1e-7)
        x=[float(active)-.5,min(3.,max(-3.,math.log2(s['d']))),on(bar),on(unit),math.log2(duration/(1000*s['d']))]
        out.append(dict(written=signature,x=x))
    return out


def note(n):return n['tick'],n['end'],n['pitch'],n['track']


def verify(p,after=None,projected=False):
    import reader,mr09,keyaudit,substitution15
    from r029 import join29
    from r024.ledger24 import fingerprint
    tr=p['round024']
    raw=keyaudit.decode(reader.verified41(p))
    keys,tempo,ppq=raw
    assert ppq==960 and keyaudit.scan(*raw)['passed']
    assert mr09.verify(p,raw)==p['mr09']['joined']
    assignments=p['fingering']['assignments']
    assert substitution15.verify(*raw,assignments)
    assert keys==sorted(map(note,assignments))
    trace=tr.get('join29')
    past=[]
    if not trace:
        assert after is None
        total=len(p['bass'])
        observations=feature_rows(p,keys,tempo,total)
        physical=None
    else:
        assert trace['before']==(after['digest'] if after else None)
        assert trace['resolved']==(after['body']['owed'] if after else [])
        new=trace['after']
        body=new['body']
        assert fingerprint(body)==new['digest']
        physical=body['physical']
        rows=physical['rows']
        actual=sorted(map(note,rows))
        joined=(actual,physical['tempo'],ppq)
        assert keyaudit.scan(*joined)['passed']
        assert substitution15.verify(*joined,rows)
        origin=body['starts'][-1]
        total=trace['keep'] or len(p['bass'])
        cut=round(960*(p['bass'][total][1] if total<len(p['bass']) else p['length']))
        assert physical['cut']==cut+origin
        assert body['closed']==(trace['keep'] is None)
        present=[(t-origin,u-origin,m,h) for t,u,m,h in actual if t>=origin]
        for r,m in trace['resolved']:
            assert p['structure'][0]['voicing'][r]==m
            assert any(t==0 and k==m and h==2 for t,u,k,h in present)
        if not projected:
            assert present==[(t,min(u,cut),m,h) for t,u,m,h in keys
                    if trace['keep'] is None or clock(tempo,cut)-clock(tempo,t)>9600000]
            if trace['keep'] is not None:
                join29.complete(p,join29.sevenths(p,trace['keep']),
                    [dict(n,tick=n['tick']-origin,end=n['end']-origin) for n in rows if n['tick']>=origin])
        observations=feature_rows(p,actual,physical['tempo'],total,origin)
        past=decode(after['body']['history30']) if after else []
        assert decode(body['history30'])==(past+observations)[-16:]
    return dict(current=observations,past=past,physical=physical,notes=keys,tempo=tempo,
                assignments=assignments,trace=trace,total=total)


def projection(slot,upper=False):
    def remove(p):
        import reader,keyaudit
        raw=keyaudit.decode(reader.verified41(p))
        a=round(960*p['bass'][slot][1])
        b=round(960*p['bass'][slot+1][1])
        def seconds(t):return clock(raw[1],t)/960000000
        for t,u,m,h in raw[0]:
            play=[(t,u)] if (u<=a or b<=t or upper and h!=2) else [(t,a),(b,u)]
            for x,y in play:
                if x<y:yield m,seconds(x),seconds(y),h
    return remove


def cases():
    material,known,exposed=map(data,PINS)
    def source(name):
        req=deepcopy(material['takes'][name]['requests'])
        req[-1]['continuation'].pop('recall')
        return req
    chain8='earlier-8-rise-harpsichord-320051-'
    chain16='earlier-16-neighbor-harpsichord-320030-'
    for lag,chain in [(8,chain8),(16,chain16)]:
        for cue in ['plain','stroke']:
            yield f'chain{lag}-{cue}',source(chain+cue)
    for k in ['rest','bare','preview','marked','different']:
        jobs=source(chain8+'plain')
        if k=='rest':jobs[1]['projection']=projection(2)
        if k=='bare':jobs[1]['projection']=projection(2,True)
        if k=='preview':jobs[-1]['continuation']['keep']=1
        if k=='marked':jobs[-1]['clauses']=[1]
        if k=='different':jobs[-1]['text']=jobs[-1]['text'].replace(' C3 ',' C3:53 ')
        yield k,jobs
    c=next(row['cfg'] for row in exposed['comparisons'] if row['cfg']['seed']==27010)
    for tag,opts in [('compound',{}),('omit',dict(rh_options=dict(omit=[10]))),
                     ('preview-first-pass',dict(continuation=dict(keep=8))),
                     ('compound-study',dict(study=dict(mode='cadence')))]:
        yield tag,[dict(c,**opts)]
    free=dict(key='C',meter='2/2',bpm=68,seed=27011,instrument='harpsichord',
              text='C3 D3 E3 F3 | E3 D3 C3 D3',school='continuo',passes=3,finish='C3*4')
    yield 'steps',[free]
    yield 'split',[dict(free,text='C3*2 F3*2 | D3:6*2 G2:54-53*2')]
    yield 'split-kept',[dict(free,text='C3*2 F3*2 | D3:6*2 G2:54-53*2',continuation=dict(keep=8))]
    for degree,fig in [('v','853'),('V','85n3')]:
        cfg=dict(known['items'][7]['first'],passes=3)
        cfg['text']=cfg['text'].replace('G2:853',f'G2:{fig}')
        yield 'held-'+degree,[cfg]
        yield 'held-kept-'+degree,[dict(cfg,continuation=dict(keep=8))]


def protected(p):
    # Include all written approaches, seventh resolutions and the appended finish.
    slots=p['structure']
    n=sum(s['cycle']==0 and s['part']==0 for s in slots)
    out=set(range(n*len(p['plans']),len(p['bass'])))
    for c in p['cadential'].get('cadences',[]):
        out.update(slots[c[k]]['event'] for k in ('approach','arrival'))
    for r in p['round024']['details'].get('approaches',[]):
        i=r['slot']
        out.update([slots[i]['event'],slots[i+1]['event']])
    return sorted(out)


def request(cfg,after):
    import reader
    updated=dict(cfg)
    if 'continuation' in cfg:updated['continuation']=dict(cfg['continuation'],after=deepcopy(after))
    before=deepcopy(updated)
    try:p=reader.chains(**updated)
    finally:assert before==updated
    v=verify(p,after,'projection' in cfg)
    return p,v


def view(p,v):
    from r024.ledger24 import fingerprint
    tr=p['round024']
    j=v['trace']
    return dict(midi=tr['sha256'],evidence=tr['evidence'],
                identity=fingerprint({k:p[k] for k in ('bass','structure','key','instrument','registration','seed')}),
                omission=tr['omit'],guard=protected(p),notes=v['notes'],tempo=v['tempo'],assignments=v['assignments'],
                pause=j['pause_ms'] if j else None,physical=v['physical'],total=v['total'],
                token=j['after']['digest'] if j else None,observations=v['current'],past=v['past'],
                entries=[x.get('entry14') for x in p['voicelines']])


def serial(x):
    return json.loads(json.dumps(x,allow_nan=False,default=lambda v:v.item()))


def baseline():
    from r029 import join29
    out={}
    for title,jobs in cases():
        token=None
        results=[]
        for n,cfg in enumerate(jobs):
            p,v=request(cfg,token)
            token=v['trace']['after'] if v['trace'] else None
            r=view(p,v)
            if title.startswith('held'):
                join29.complete(p,join29.sevenths(p,None),v['assignments'])
            if title in ('rest','bare') and n==1:
                middle=v['current'][2]
                assert middle is None if title=='rest' else middle['x'][0]==-.5
            if title.startswith('split'):
                assert any(r is None for r in v['current'])
            results.append(r)
        out[title]=results
        print(title,results[-1]['midi'][:12],len(v['past']),sum(r is None for r in v['past']),flush=True)
    return out


if __name__=='__main__':
    seal=enter(R041)
    LOCAL.mkdir(parents=True,exist_ok=True)
    out=baseline()
    (LOCAL/'reference.json').write_text(json.dumps(dict(seal=seal,pins=PINS,rows=serial(out)),sort_keys=True))
