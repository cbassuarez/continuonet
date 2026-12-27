"""Single native run. Compact evidence is private to the local audit."""
from pathlib import Path
import json,os,sys
from hashlib import sha256
for key in ('OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[key]='1'
D=Path(__file__).resolve().parent
PRE=D.parents[1]
ROOT=PRE.parent
LOCAL=ROOT/'local/round054/arrival'
P=ROOT/'local/round053/player-6dcb41c88097'
PIN='1f70325aa2844bea4b4118f4c3418005efbec15ba4f4ca049e28ad3e9b60d525'
read=lambda p:json.loads(p.read_bytes())
digest=lambda p:sha256(p.read_bytes()).hexdigest()
paths=dict(fresh=PRE/'round053/fresh/panel.json',prior=PRE/'round045/transfer/panel.json',
           old=PRE/'round053/fresh/results.json')
def init():
    assert __debug__ and sys.dont_write_bytecode and digest(P.with_suffix('.zip'))==PIN
    manifest=read(P/'r053/manifest.json')
    assert sha256(json.dumps(manifest['files'],sort_keys=True).encode()).hexdigest()==manifest['sha256']
    for f,v in manifest['files'].items():assert digest(P/f)==v
    os.chdir(P)
    sys.path.insert(0,str(P))
    global reader,keyaudit,substitution15,mr09
    import reader,keyaudit,substitution15,mr09
    assert Path(reader.__file__).parent==P
def inspect(source,index,item,answer=False):
    cfg=item['cfg']
    n=len(cfg['text'].replace('|',' ').split())
    job=dict(source=source,index=index,answer=answer,design=item['design'],
             family=item.get('family','763'),degree=item.get('degree',item.get('quality')),key=cfg['key'],
             inst=cfg['instrument'],seed=cfg['seed'])
    try:p=reader.chains(**cfg,**(dict(answer=n-1) if answer else {}))
    except ValueError as e:return dict(job,refusal=str(e)[:300])
    raw=reader.verified53(p)
    ns,tempo,ppq=decoded=keyaudit.decode(raw)
    assert ppq==960 and keyaudit.scan(*decoded)['passed']
    assert substitution15.verify(*decoded,p['fingering']['assignments'])
    assert mr09.verify(p,decoded)==p['mr09']['joined']
    doc=reader.performance(p)
    assert doc['midi']==sha256(raw).hexdigest()
    contacts=doc['contacts']
    assert sorted((a['start'],a['stop'],a['pitch'],a['track']) for a in contacts)==ns
    physical=doc['summary']['physical']
    job.update(midi=doc['midi'],missing=len(physical['missing']),unresolved=physical['unresolved_exact'],
               tempo=tempo,positions=[])
    for k in range(cfg['passes']):
        i=(k+1)*n-1
        role='return' if k+1<cfg['passes'] else 'prefinish' if cfg.get('finish') else 'terminal'
        pos=dict(slot=i,role=role)
        job['positions'].append(pos)
        for tag,j in [('approach',i-1),('landing',i)]:
            s=p['structure'][j]
            assert s['event']==j and not s['part']
            t,z=round(s['t']*960),round((s['t']+s['d'])*960)
            v=p['voicelines'][j]
            pos[tag]=dict(start=t,stop=z,b=s['b'],grip=list(s['voicing']),degrees=s['degrees'],
                voices=v.get('voices',[]),strikes=v.get('strikes',[]),
                contacts=[[a['start'],a['stop'],a['pitch'],a['track'],a['physical']['finger'],
                           a['kind'],a['line']['voices'],a['line']['status']]
                          for a in contacts if a['start']<z and t<a['stop']])
    return job
def main():
    init()
    LOCAL.mkdir(parents=True,exist_ok=True)
    log=dict(archive=PIN,plan=digest(D/'PLAN.md'),script=digest(D/'capture.py'),inputs={k:digest(v) for k,v in paths.items()},status={})
    old=read(paths['old'])['jobs']
    out=LOCAL/'evidence.jsonl'
    with out.open('w') as f:
        for src in ('fresh','prior'):
            jobs=read(paths[src])
            assert len(jobs)==(32 if src=='fresh' else 96)
            for i,item in enumerate(jobs):
                for answer in ((False,True) if src=='fresh' and old[i]['requested'].get('status')=='played' else (False,)):
                    row=inspect(src,i,item,answer)
                    if src=='fresh':assert row.get('midi')==old[i]['requested' if answer else 'ordinary']['midi']
                    ident=f"{src}-{i}"+('-turn' if answer else '')
                    log['status'][ident]=row.get('midi',row.get('refusal'))
                    f.write(json.dumps(row,default=lambda v:v.item(),separators=(',',':'))+'\n')
                    f.flush()
                    print(ident,row.get('refusal','ok'),flush=True)
    log['output']=digest(out)
    (D/'capture.json').write_text(json.dumps(log,indent=1)+'\n')
if __name__=='__main__':main()
