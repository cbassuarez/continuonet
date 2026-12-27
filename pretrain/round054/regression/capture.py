"""Read a sealed player in an isolated process. Keep detailed comparison files local."""
from collections import Counter
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile
import json,sys,os,traceback
for k in ('OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[k]='1'
D=Path(__file__).resolve().parent
PRE=D.parents[1]
LOCAL=PRE.parent/'local/round054/regression'
sys.path[:0]=[str(PRE)]
from round052 import regression as suite
prior=suite.prior
read=lambda p:json.loads(p.read_bytes())
digest=lambda b:sha256(b).hexdigest()
jsonbytes=lambda x:json.dumps(x,sort_keys=True,default=lambda v:v.item(),allow_nan=False,separators=(',',':')).encode()
finger=lambda x:digest(jsonbytes(x))
old=read(PRE/'round053/checks.json')
indexed={(r['group'],r['index']):r for r in old['timing']}

def requests():
    frozen=suite.binds('frozen')
    special={}
    for group in ('development','new','controls'):
        panel=suite.binds(group)
        assert panel['frozen']==digest((suite.binddir/'binds/frozen.json').read_bytes())
        for j,(req,row) in enumerate(zip(frozen[group],panel['results'],strict=True)):
            if group=='development':special[row['original']]=row
            else:yield group,j,req['cfg'],req.get('degree'),row
    assert len(special)==8
    for j,(req,row) in enumerate(zip(prior.read('stress/frozen.json')['requests'],prior.read('stress/results.json')['results'],strict=True)):
        yield 'stress',j,req['cfg'],req['degree'],special.get(row['result'],row)
    for j,(cfg,degree) in enumerate(prior.development()):
        yield 'short',j,cfg,degree,None
    extra=read(PRE/'round045/transfer/panel.json')
    for j in (22,50,95):yield 'extra',j,extra[j]['cfg'],None,None

def check(path,version,pin):
    assert __debug__ and sys.dont_write_bytecode
    archive=path.with_suffix('.zip')
    assert digest(archive.read_bytes())==pin
    if version=='053':assert pin==old['archive']
    with ZipFile(archive) as pkg:
        for name in pkg.namelist():
            if name.endswith('/'):continue
            assert pkg.read(name)==(path/name).read_bytes(),name
    manifest=read(path/('r'+version)/'manifest.json')
    assert digest(json.dumps(manifest['files'],sort_keys=True).encode())==manifest['sha256']
    for name,v in manifest['files'].items():assert digest((path/name).read_bytes())==v
    os.chdir(path)
    sys.path.insert(0,str(path))

def save(group,j,cfg,degree,match):
    p=reader.chains(**cfg,**({'ending':'plain'} if arm=='plain' else {}))
    info=p['round024']
    assert info['model']=='R'+version
    raw=reader.verified53(p)
    ns,tempo,ppq=decoded=keyaudit.decode(raw)
    doc=reader.performance(p)
    assert doc['midi']==digest(raw)
    assert sorted((a['start'],a['stop'],a['pitch'],a['track']) for a in doc['contacts'])==ns
    rows=p['fingering']['assignments']
    assert sorted((r['tick'],r['end'],r['pitch'],r['track']) for r in rows)==ns
    bad=[]
    def test(ok,label):
        if not ok:bad.append(label)
    test(ppq==960 and keyaudit.scan(*decoded)['passed'],'keys')
    test(substitution15.verify(*decoded,rows),'hands')
    test(mr09.verify(p,decoded)==p['mr09']['joined'],'mr09')
    test(not doc['summary']['physical']['missing'],'assignment')
    test(not doc['summary']['physical']['unresolved_exact'],'unresolved')
    if degree:
        try:test(not prior.confirm(p,degree),'arrival')
        except AssertionError:bad.append('unconfirmed')
    holds=join29.sevenths(p,None)
    try:join29.complete(p,holds,rows)
    except ValueError as e:bad.append('seventh '+str(e))
    marks=[m for m in back44.motions(p) if back44.physical(p,m)]
    proof=info.get('binds26')
    if proof:test(proof['selected'] and (proof['replayed'] or proof['shifted']),'binds26')
    act=p.get('strokes24',{})
    auto=act.get('automatic52')
    if auto:
        from r024.strokes import strokes24
        test(act['applied'] and act['mode']=='rise' and digest(strokes24.verify(p))==doc['midi'],'automatic52')
    if arm=='old':
        before=act['reference'] if auto else doc['midi']
        test(bool(auto)==((group,j) in indexed) or group=='extra','timing')
        if auto and group!='extra':
            t=indexed[group,j]
            test(cfg==t['request'] and (before,doc['midi'],act['change']['event'])==(t['before'],t['after'],t['event']),'timing source')
        if match:
            test(before==match['result'],'source MIDI')
            if proof:test(proof['source']==match['original'] and json.loads(jsonbytes(proof))==match['report'][0],'source proof')
    return dict(midi=doc['midi'],tempo=tempo,mpb=[r['mpb'] for r in p['trajectory']],hands=rows,
        bass=finger([p[k] for k in ('instrument','meter','seed','key','registration','bass','expanded')]),
        written=finger(p['structure']),acts=p['actions'],trace=info.get('performance54'),
        support=info.get('support54'),auto=bool(auto),flight='anticipate25' in info,bind=finger(proof) if proof else None,
        pinned=proof['pinned'] if proof else 0,delayed=bool(proof and proof['shifted']),
        marks=sorted(marks),holds=sorted(holds),bad=bad,start=round(960*p['structure'][-1]['t']),
        end=p['voicelines'][-1].get('ending54'),grip=p['structure'][-1]['voicing'],b=p['structure'][-1]['b'])

if __name__=='__main__':
    path,arm,pin=sys.argv[1:]
    path=Path(path).resolve()
    version='053' if arm=='old' else '054'
    assert arm in ('old','plain','normal')
    bank=list(requests())
    assert len(bank)==400
    check(path,version,pin)
    import reader,keyaudit,substitution15,mr09
    from r029 import join29
    from r044 import back44
    from r043 import rehearse43
    assert Path(reader.__file__).parent==path and reader.chains is getattr(reader,'round'+version)
    LOCAL.mkdir(exist_ok=True,parents=True)
    with (LOCAL/f'{arm}-{path.name}.jsonl').open('wb') as f:
        for k,(name,j,cfg,degree,match) in enumerate(bank):
            ordinary=rehearse43.ordinary(cfg)
            entry=dict(group=name,j=j,cfg=finger(cfg),archive=pin,script=digest(Path(__file__).read_bytes()),ordinary=ordinary)
            if arm=='plain' and not ordinary:entry['skip']=True
            else:
                try:entry.update(save(name,j,cfg,degree,match))
                except Exception:
                    entry['bad']=[traceback.format_exc()[-850:]]
            f.write(jsonbytes(entry)+b'\n')
            f.flush()
            if k%20==0 or entry.get('bad') or (entry.get('trace') or {}).get('status')=='played' or name=='extra':
                print(k,name,j,entry.get('bad'),entry.get('trace'),flush=True)
