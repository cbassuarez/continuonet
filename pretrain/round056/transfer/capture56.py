"""One sealed process per version, without replaying a failed request."""
import json,os,sys,traceback,gzip
from copy import deepcopy
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile
for var in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS'):os.environ[var]='1'
D=Path(__file__).resolve().parent
ROOT=D.parents[2]
OUT=ROOT/'local/round056/transfer'
OLD='player-f064816d40a2'
LOCK='c1937b5ba4f0d100f77c7e9bc8eb9ae74d419c7245f49f6e25bbbced2afc988b'
encode=lambda v:json.dumps(v,sort_keys=True,allow_nan=False,separators=(',',':'),default=lambda x:x.item()).encode()
sha=lambda b:sha256(b).hexdigest()
fp=lambda x:sha(encode(x))
digest=lambda p:sha(p.read_bytes())
read=lambda p:json.loads(p.read_bytes())
def locked():
    d=read(D/'frozen.json')
    assert digest(D/'panel.json')==d['panel']==LOCK
    assert digest(D/'freeze56.py')==d['design'] and digest(D/'PLAN.md')==d['plan']
    return read(D/'panel.json')
def initialize(path,pin):
    assert __debug__ and sys.dont_write_bytecode
    arc=path.with_suffix('.zip')
    assert digest(arc)==pin
    with ZipFile(arc) as z:
        for n in z.namelist():
            if not n.endswith('/'):assert z.read(n)==(path/n).read_bytes(),n
    os.chdir(path)
    sys.path.insert(0,str(path))
    global reader,keyaudit,substitution15,mr09,join29,contact29,back44
    import reader,keyaudit,substitution15,mr09
    from r029 import join29
    from r029.contact import contact29
    from r044 import back44
    assert Path(reader.__file__).parent==path

def play(cfg,ident,prior):
    kwargs=deepcopy(cfg)
    wanted=fp(kwargs)
    try:p=reader.chains(**kwargs)
    except ValueError as exc:return dict(state='refused',why=str(exc)[:400]),None
    finally:assert fp(kwargs)==wanted
    tr=p['round024']
    raw=reader.verified24(p)
    ns,tempo,ppq=dec=keyaudit.decode(raw)
    doc=reader.performance(p)
    assert sha(raw)==doc['midi'] and ppq==960
    assert sorted((c['start'],c['stop'],c['pitch'],c['track']) for c in doc['contacts'])==ns
    assert keyaudit.scan(*dec)['passed'] and substitution15.verify(*dec,p['fingering']['assignments'])
    assert mr09.verify(p,dec)==p['mr09']['joined']
    stats=doc['summary']['physical']
    assert not stats['missing'] and not stats['unresolved_exact']
    packet=cfg.get('continuation',{})
    keep=packet.get('keep')
    cut=round(960*(p['bass'][keep][1] if keep else p['length']))
    hand=tr.get('join29')
    previous=None
    if hand:
        previous=hand['after']
        body=previous['body']
        merged=body['physical']
        assert hand['source']==doc['midi'] and contact29._valid(merged)
        if prior:
            assert hand['before']==prior['digest']
            for _,m in prior['body']['owed']:
                assert any(c['track']==2 and c['pitch']==m and c['tick']==body['starts'][-1] for c in merged['rows'])
        off=body['starts'][-1]
        assert cut==merged['cut']-off
        hands=[contact29._shift(c,-off) for c in merged['rows'] if c['tick']>=off]
        stamps=[[t-off,v] for t,v in merged['tempo'] if t>=off]
        assert stamps==[[t,v] for t,v in tempo if t<cut]
        allowed=[(t,min(u,cut),m,h) for t,u,m,h in ns if t<cut]
        assert all((r['tick'],r['end'],r['pitch'],r['track']) in allowed for r in hands)
    else:
        assert not packet
        hands=p['fingering']['assignments']
        stamps=tempo
    required=join29.sevenths(p,keep)
    seventh={}
    for i,r in required.items():
        try:join29.complete(p,{i:r},hands)
        except ValueError as e:issue=str(e)
        else:issue=None
        seventh[i]=dict(degree=r['degree'],clause=r['clause'],faults=r.get('faults',[]),issue=issue)
    slots=p['structure'][:keep]
    assert all(j==s['event'] for j,s in enumerate(slots))
    lines=p['voicelines'][:len(slots)]
    motion=sorted(m for m in back44.motions(p) if m[1]<len(slots))
    core=lambda r:(r['tick'],r['end'],r['pitch'],r['track'])
    actions=[dict(t=round(c['on']*960),m=c['m'],kind=c['kind'],event=c['event']) for c in p['actions'] if c['hand']=='R' and round(c['on']*960)<cut]
    record=dict(state='ok',model=tr['model'],midi=doc['midi'],seed=p['seed'],meter=p.get('time_signature'),
              bass=p['bass'][:len(slots)],slots=slots,clock=stamps,cut=cut,hands=hands,actions=actions,required=seventh,
              notes=fp(sorted(core(r) for r in hands)),motions=motion,
              binds=[[i,*v['prior']] for i,v in enumerate(lines) if v.get('prior')],
              hearing=[v.get('heard_beats',[]) for v in lines],forecast=[v.get('rhythm_forecast') for v in lines],
              metric=[item['meter'] for item in doc['events'][:len(slots)]],
              performance=tr.get('performance54'),interior=tr.get('interior',{}).get('rows'),
              auto=bool(p.get('strokes24',{}).get('automatic52')),hand=hand and
                  dict(before=hand['before'],after=previous['digest'],pause=hand['pause_ms'],edits=hand['edits'],owed=body['owed']))
    return record,previous

if __name__=='__main__':
    path=Path(sys.argv[1]).resolve()
    bank=locked()
    pin=sys.argv[2]
    initialize(path,pin)
    OUT.mkdir(parents=True,exist_ok=True)
    rows=[]
    for j,item in enumerate(bank):
        prior=None
        for mode,cfg in item['jobs'].items():
            request=dict(cfg)
            if mode=='lead':request.update(continuation=dict(keep=item['width']))
            if mode=='return_' and prior:request.update(continuation=dict(after=prior))
            try:
                if mode=='return_' and not prior:rec=dict(state='no prior')
                else:
                    rec,new=play(request,(j,mode),prior)
                    if mode=='lead':prior=new
            except Exception:
                rec=dict(state='invalid',why=traceback.format_exc()[-800:])
            result=dict(index=j,mode=mode,design=item['design'],pickup=item['pickup'],sig=cfg['meter'],
                        inst=cfg['instrument'],input=fp(request),**rec)
            print(j,mode,rec['state'],rec.get('why',''),flush=True)
            rows.append(result)
    data=dict(archive=pin,lock=LOCK,script=digest(D/'capture56.py'),rows=rows)
    (OUT/(path.name+'.json.gz')).write_bytes(gzip.compress(encode(data),mtime=0))
