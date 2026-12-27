"""Run the sealed R056 reader on each locked whole job exactly once."""
import json,sys,os,traceback
from pathlib import Path
from hashlib import sha256
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','VECLIB_MAXIMUM_THREADS'):
    os.environ[key]='1'
D=Path(__file__).resolve().parent
PRE=D.parents[1]
LOCAL=PRE.parent/'local'
OUT=LOCAL/'round057/transfer'
LOCK='e76e0a4685a5f7f1a674f18fc898817d9bdc42e6dd08c9cc9f8062a9edf8e060'
ZIP='294b18a1a646025fd7e073ade3a3d4b6ec7d93b9ab074e089fef8684b23c5077'
PLAYER=LOCAL/'round056/player-67eddc763680'
def checked(p,sha):
    data=p.read_bytes()
    assert sha256(data).hexdigest()==sha
    return data
def load():
    assert sys.dont_write_bytecode and __debug__
    lock=json.loads(checked(D/'frozen.json',LOCK))
    checked(D/'PLAN.md',lock['plan'])
    checked(D/'freeze57.py',lock['design'])
    for p,h in lock['helpers'].items():checked(PRE/p,h)
    return json.loads(checked(D/'panel.json',lock['panel']))
def save(p,data):
    raw=(json.dumps(data,indent=1,allow_nan=False,default=lambda v:v.item())+'\n').encode()
    if p.exists():assert p.read_bytes()==raw
    else:p.write_bytes(raw)
def init():
    sys.path.insert(0,str(PRE/'round033/recognize'))
    import run as fixed33
    assert fixed33.CLOCK==750000 and fixed33.pins(PLAYER,True)['archive']==ZIP
    fixed33.init(PLAYER)
    sys.path.insert(0,str(PRE/'round054/behavior'))
    global driver
    import read54 as driver
    sys.path.insert(0,str(PLAYER))
    assert driver.fixed33 is fixed33

def trial(job):
    w=job['width']
    q=job['whole']
    r,_=driver.trial(q,w,'whole')
    if r['status']!='played':return r
    notes=driver.check42.keys(r['rows'])
    assert r['cut']==27*960 and r['tempo'] and all(v==750000 for t,v in r['tempo'])
    assert r['instrument']==q['instrument']
    assert all(y['t']==x['t']+12 and (x['b'],x['d'])==(y['b'],y['d'])
               for x,y in zip(r['structure'][:w],r['structure'][w:-1],strict=True))
    assert all((round(s['t']*960),s['b']) in {(t,m) for t,u,m,h in notes if h==0} for s in r['structure'])
    joins=[]
    if job['degree']:
        quality=4 if job['degree']=='V' else 3
        for i in (w-2,2*w-2):
            a,b=r['structure'][i:i+2]
            root=b['b']%12
            tick=round(b['t']*960)
            until=round((b['t']+b['d'])*960)
            common=[m for t,u,m,h in notes if h==2 and t<tick<u and m%12==root and m in a['voicing'] and m in b['voicing']]
            third=sorted({m for t,u,m,h in notes if h==2 and t<until and tick<u and (m-root)%12==quality and m in b['voicing']})
            joins.append(dict(slot=i,held=common,third=third,ok=len(common)==1 and bool(third) and r['by_join'].get(i) is True))
    return dict(status=r['status'],midi=r['midi'],registration=r['registration'],judge=r['judge'],by_join=r['by_join'],
                checked=joins,notes=notes,tempo=r['tempo'],hands=driver.fp(r['rows']))
def compare(a,b):
    if a['status']!='played' or b['status']!='played':return dict(skipped=True)
    def hits(x,k):return {(t,m) for t,u,m,h in x['notes'] if k==h}
    def upper(x):return {t for t,_ in hits(x,2)}
    return dict(attacks=len(upper(a)^upper(b)),keys=len(hits(a,2)^hits(b,2)),bass=len(hits(a,0)^hits(b,0)),
                lower=len(hits(a,1)^hits(b,1)),notes=a['notes']!=b['notes'],clock=a['tempo']!=b['tempo'],
                registration=a['registration']!=b['registration'])
def main():
    jobs=load()
    assert len(jobs)==24
    OUT.mkdir(parents=True,exist_ok=True)
    init()
    rows=[]
    for j,job in enumerate(jobs):
        try:x=trial(job)
        except Exception:x=dict(status='error',why=traceback.format_exc()[-800:])
        print(j,x['status'],x.get('why',''),flush=True)
        rows.append(dict(index=j,line=job['line'],score=job['whole'],**x))
        save(OUT/f'{j:02}.json',rows[-1])
    pairs=[]
    for i in range(0,len(rows),4):
        for j in (i,i+1):
            a,b=rows[j],rows[j+2]
            assert a['score']['meter']=='3/4' and b['score']==dict(a['score'],meter='6/8')
            pairs.append(dict(left=j,right=j+2,**compare(a,b)))
    compact=[]
    for x in rows:
        r={k:v for k,v in x.items() if k not in ('notes','tempo','score')}
        if x['status']=='played':
            r.update(events=len(x['notes']),notes=driver.fp(x['notes']),clock=driver.fp(x['tempo']))
        compact.append(r)
    n=sum(x['status']=='played' for x in rows)
    gated=sum(x.get('judge')=='accepted' and all(v is True for v in x['by_join'].values()) for x in rows)
    joins=[v for x in rows for v in x.get('checked',[])]
    totals=dict(played=n,accepted=gated,sevenths=len(joins),resolved=sum(x['ok'] for x in joins),
                **{k:sum(bool(r.get(k)) for r in pairs) for k in ('attacks','keys','bass','lower','notes','clock','registration','skipped')})
    print(totals)
    save(D/'baseline.json',dict(lock=LOCK,archive=ZIP,script=sha256(Path(__file__).read_bytes()).hexdigest(),
         quarter_us=750000,totals=totals,pairs=pairs,rows=compact))
if __name__=='__main__':main()
