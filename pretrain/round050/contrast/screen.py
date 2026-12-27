"""Sealed R050 native reader. Run from the project root with .venv/bin/python -IB."""
import json,os,sys
from pathlib import Path
from hashlib import sha256
from concurrent.futures import ProcessPoolExecutor
for k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','VECLIB_MAXIMUM_THREADS'):
    os.environ[k]='1'
D=Path(__file__).resolve().parent
OUT=D.parents[2]/'local/round050/contrast'
PLAYER=OUT.parent/'player-6e58f7de94af'
ZIP='e6a92a90f964bddeca40fd9a7005a5454688708e02c7f2b83783f4bd3ef4d691'
GRIDS=['C3 A2 D3 | E3:6 F3 G2',
       'F3 E3:6 A2 | D3 F3 G2',
       'F3*1.5 E3:6*1.5 | A2*1.5 D3*1.5 | F3*1.5 G2*1.5',
       'C3*2 E3:6*2 F3*2 | A2*2 D3*2 G2*2']
NAMES={'3/4':('chaconne','passacaille'),'6/8':('sicilienne','gigue')}
ALIASES={'chaconne':['ciaccona','ciacona','chacone','chacona'],
         'passacaille':['passacaglia','passacalio','pasacalle'],
         'sicilienne':['siciliano','siciliana','siciliene'],'gigue':['giga','jig']}

def dump(x):return json.dumps(x,sort_keys=True,default=lambda n:n.tolist(),allow_nan=False)
def sha(x):return sha256(x).hexdigest()
def start():
    global reader,keyaudit,mr09,substitution15,join29
    os.chdir(PLAYER);sys.path.insert(0,str(PLAYER))
    import reader,keyaudit,mr09,substitution15
    from r029 import join29
    assert Path(reader.__file__).parent==PLAYER

def take(cfg,style,word):
    try:p=reader.chains(**cfg,style=word)
    except Exception as e:return dict(error=type(e).__name__,message=str(e)[:1200])
    midi=reader.verified50(p)
    raw=keyaudit.decode(midi)
    notes,tempo,q=raw
    log=p['round024']
    assert log['style']==p['mr06']['style']==style and 'pulse33' not in log
    assert log['school']=='continuo' and not log.get('bar25')
    assert sha(midi)==log['sha256'] and q==960 and keyaudit.scan(*raw)['passed']
    assert mr09.verify(p,raw)==p['mr09']['joined']
    rows=p['fingering']['assignments']
    assert substitution15.verify(*raw,rows)
    assert notes==sorted((r['tick'],r['end'],r['pitch'],r['track']) for r in rows)
    assert notes==sorted((round(r['on']*q),round(r['end']*q),r['m'],0 if r['bass'] else
                  1 if r['hand']=='L' else 2) for r in p['actions'])
    try:
        verdict=join29.judge(p,{},None,None)
        assert verdict['pause_ms']==verdict['edits']==0
        assert verdict['after']['body']['physical']['rows']==rows
        judge='accepted'
    except (AssertionError,ValueError) as e:judge=str(e) or type(e).__name__
    gates=[]
    for line in p['voicelines']:
        for v in line.get('priority05',[]):
            x=v['scores'][0]['site']
            assert x['style']==style
            gates.append(dict(slot=v['slot'],head=v['head'],tilt=v['tilt'],sig=x['signature'],place=x['place'],
                       chosen=v['chosen'],p=v['probabilities'],peers=v['scores'][0]['n'],applied=v['applied']))
    return dict(sha=sha(midi),notes=notes,tempo=tempo,rows=rows,registration=p['registration'],judge=judge,
                meter=p['time_signature'],bass=p['bass'],style=log['style'],mode=p['mr06']['mode'],
                lines=[{k:v for k,v in r.items() if k in ('slot','type','family','action','rank')} for r in p['voicelines']],
                gates=gates,read=[(n['i'],n['m'],round(q*n['on']),round(q*n['end']),n['kind']) for n in p['actions'] if n['hand']=='R'])
def one(job):
    k,seed,meter=job
    cfg=dict(text=GRIDS[k],meter=meter,seed=seed,bpm=80,passes=1,finish='C3*3',instrument='harpsichord',
             timing='micro',key='C',florid=1,school='continuo')
    a,b=NAMES[meter]
    x,y=[take(cfg,z,z) for z in (a,b)]
    aliases={}
    if k==0 and seed==50101:
        for z,v in [(a,x),(b,y)]:
            for w in ALIASES[z]:
                alias=take(cfg,z,w)
                aliases[w]=dict(canonical=z,identical=dump(alias)==dump(v),sha=alias.get('sha'),error=alias.get('error'))
    ident=f"{k+1}-{meter[0]}-{seed}"
    data=dict(id=ident,cfg=cfg,a=x,b=y,aliases=aliases)
    (OUT/f'{ident}.json').write_text(dump(data)+'\n')
    note='problem' if 'error' in x or 'error' in y else 'diff' if x['sha']!=y['sha'] else 'same'
    return ident,note,len(x.get('gates',[])),x.get('message','')[:100]
def jobs():
    return [(k,s,m) for s in range(50101,50121) for k in range(len(GRIDS)) for m in NAMES]
if __name__=='__main__':
    if not __debug__:raise RuntimeError('assertions required')
    assert sha(PLAYER.with_suffix('.zip').read_bytes())==ZIP
    for k,h in json.loads((PLAYER/'r050/manifest.json').read_bytes())['files'].items():
        assert sha((PLAYER/k).read_bytes())==h
    OUT.mkdir(exist_ok=True,parents=True)
    with ProcessPoolExecutor(2,initializer=start) as workers:
        for i,r in enumerate(workers.map(one,jobs())):
            if i<8 or i%20==0 or r[1]!='same':print(i,r,flush=True)
