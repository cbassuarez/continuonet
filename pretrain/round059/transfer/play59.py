"""One serial pass, all 64 ordinary title calls. Retain declines and errors."""
from pathlib import Path
from copy import deepcopy
from hashlib import sha256
import json,sys,gzip,traceback,os
from zipfile import ZipFile
for v in ('OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):os.environ[v]='1'
D=Path(__file__).resolve().parent
PRE=D.parents[1]
L=PRE.parent/'local'
OUT=L/'round059/transfer'
LOCK='865733855cd218d0f195bb9e440c67456550ca37b19c28fbddd69e5978dd5cf6'
BASE='player-19c3d6059941'
SEAL='03d361d45d47daa63d533d953294c09a55bb45fe5ce20baef46850a7a48433eb'
sha=lambda x:sha256(x).hexdigest()
digest=lambda p:sha(p.read_bytes())
encode=lambda x:json.dumps(x,allow_nan=False,sort_keys=True,separators=(',',':'),default=lambda y:y.item()).encode()
fp=lambda x:sha(encode(x))
def locked():
    assert __debug__ and sys.dont_write_bytecode and digest(D/'frozen.json')==LOCK
    frozen=json.loads((D/'frozen.json').read_bytes())
    for key,filename in [('panel','panel.json'),('plan','PLAN.md'),('design','freeze59.py')]:
        assert digest(D/filename)==frozen[key]
    assert digest(PRE/'round033/recognize/run.py')==frozen['clock']
    jobs=json.loads((D/'panel.json').read_bytes())
    return [(j,job,dict(job['whole'],style=title)) for j,job in enumerate(jobs) for title in job['styles']],frozen['bodies']
def init(path,pin):
    sys.path.insert(0,str(PRE/'round033/recognize'))
    import run as fixed
    assert fixed.CLOCK==750000 and fixed.pins(path,True)['archive']==pin
    with ZipFile(path.with_suffix('.zip')) as z:
        for f in z.namelist():
            if not f.endswith('/'):assert z.read(f)==(path/f).read_bytes()
    fixed.init(path)
    return fixed

def play(fixed,job,cfg,shape):
    import reader,keyaudit,substitution15,mr09
    from r029 import join29
    from r044 import back44
    from r055 import guard55
    w=job['width']
    requested=deepcopy(cfg)
    try:
        with fixed.fixed(2*w+1):
            p=reader.chains(**requested)
    except (reader.NoReading,ValueError) as exc:
        return dict(state='declined',reason=str(exc)[:650])
    finally:assert requested==cfg
    tr=p['round024']
    assert tr['style']==cfg['style'] and p['instrument']==cfg['instrument'] and p['seed']==cfg['seed']
    assert p['length']==27 and len(p['bass'])==2*w+1 and list(p['time_signature'])==list(map(int,cfg['meter'].split('/')))
    raw=reader.verified24(p)
    notes,tempo,ppq=dec=keyaudit.decode(raw)
    doc=reader.performance(p)
    rows=p['fingering']['assignments']
    assert ppq==960 and tempo and all(v==750000 for _,v in tempo) and all(x['mpb']==750000 for x in p['trajectory'])
    assert keyaudit.scan(*dec)['passed'] and substitution15.verify(*dec,rows)
    assert mr09.verify(p,dec)==p['mr09']['joined']
    assert sha(raw)==doc['midi'] and not doc['summary']['physical']['missing'] and not doc['summary']['physical']['unresolved_exact']
    assert notes==sorted((n['start'],n['stop'],n['pitch'],n['track']) for n in doc['contacts'])
    assert notes==sorted((n['tick'],n['end'],n['pitch'],n['track']) for n in rows)
    assert notes==sorted((round(n['on']*960),round(n['end']*960),n['m'],0 if n['bass'] else 1 if n['hand']=='L' else 2) for n in p['actions'])
    slots=p['structure']
    assert [[s['t'],s['d'],s['b']] for s in slots]==shape['slots']
    assert [(t,m) for t,u,m,h in notes if h==0]==[(round(t*960),m) for t,_,m in shape['slots']]
    holds=join29.sevenths(p,None)
    fault=[]
    try:
        join29.complete(p,holds,rows)
        judge=join29.judge(p,{},None,None)
        assert judge['after']['body']['physical']['rows']==rows and not judge['pause_ms'] and not judge['edits']
    except (ValueError,AssertionError) as exc:fault.append('join '+str(exc))
    marks=sorted(back44.motions(p))
    realized=[x for x in marks if back44.physical(p,x)]
    if marks!=realized:fault.append('motion')
    prior=[]
    for i,s in enumerate(p['voicelines']):
        if s.get('prior'):
            k,m=s['prior'];t=round(slots[i]['t']*960)
            if slots[i]['voicing'][k]!=m or (t,m,2) not in {(a,n,h) for a,b,n,h in notes}:fault.append('prior '+str(i))
            prior.append((i,k,m))
    joins=[]
    if job['degree']:
        for i in (w-2,2*w-2):
            a,b=slots[i:i+2]
            at=round(960*b['t']); stop=round(960*(b['t']+b['d']))
            local=b['b']%12
            carry=[m for t,u,m,h in notes if h==2 and t<at<u and m in a['voicing'] and m in b['voicing'] and m%12==local]
            pc=(local+(4 if job['degree']=='V' else 3))%12
            third=sorted({m for t,u,m,h in notes if h==2 and m%12==pc and m in b['voicing'] and t<stop and u>at})
            if len(carry)!=1 or not third or i not in holds or holds[i]['degree']!=job['degree']:fault.append('written '+str(i))
            joins.append(dict(slot=i,degree=job['degree'],carry=carry,third=third,
                              support=[round(v/join29.MS,4) for v in guard55.coverage(p,i)]))
    return dict(state='played',model=tr['model'],midi=doc['midi'],notes=notes,hands=rows,clock=tempo,
        registration=fp(p['registration']),marks=marks,real=realized,prior=prior,joins=joins,
        faults=fault,protected=sorted(holds),voicings=[s['voicing'] for s in slots],finish=tr.get('performance54'),
        trace={k:v for k,v in tr.items() if '59' in k},line59=[[i,k,v] for i,line in enumerate(p['voicelines']) for k,v in line.items() if '59' in k])
def main(path,pin):
    roster,shapes=locked()
    assert len(roster)==64
    path=path.resolve()
    if path.name==BASE:assert pin==SEAL
    fixed=init(path,pin)
    OUT.mkdir(parents=True,exist_ok=True)
    results=[]
    for i,(j,job,cfg) in enumerate(roster):
        try:r=play(fixed,job,cfg,shapes[job['line']])
        except Exception:r=dict(state='invalid',reason=traceback.format_exc()[-800:])
        results.append(dict(index=i,job=j,line=job['line'],role=job['role'],cfg=cfg,**r))
        print(i,cfg['style'],r['state'],r.get('reason',r.get('faults')),flush=True)
    out=dict(player=path.name,archive=pin,panel=LOCK,script=digest(D/'play59.py'),rows=results)
    dest=OUT/(path.name+'.json.gz')
    content=gzip.compress(encode(out),mtime=0)
    if dest.exists():assert dest.read_bytes()==content
    else:dest.write_bytes(content)
if __name__=='__main__':
    path,pin=(L/'round058'/BASE,SEAL) if len(sys.argv)==1 else (Path(sys.argv[1]),sys.argv[2])
    main(path,pin)
