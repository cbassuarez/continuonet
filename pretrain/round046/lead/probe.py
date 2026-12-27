"""Seventeen previously exposed R040 jobs with an ordinary R044 rehearsal."""
from pathlib import Path
import hashlib,json,sys,os
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
LOCAL=ROOT/'local/round046/lead'
OLD=ROOT/'pretrain/round045/obligations'
R044=ROOT/'local/round044/player-c54b40fc27ad'
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p):return json.loads(p.read_bytes())
assert sha((OLD/'inspect45.py').read_bytes())=='2e5257ba203ab3a799cdd1d62021a5402e220e41f721311f238d6b31fea81274'
sys.path.insert(0,str(OLD))
import inspect45 as c
CASES=c.IDX+[r['index'] for r in c.CROSS if r['group']==40 and r['rehearsal'] and not r['faults']]
assert len(CASES)==17


def init(path):
    path=Path(path).resolve()
    if path==R044:return c.enter()
    assert sys.dont_write_bytecode and __debug__
    os.chdir(path)
    sys.path.insert(0,str(path))
    m=next((path/k/'manifest.json' for k in ('r046','r045','r044') if (path/k/'manifest.json').exists()))
    doc=read(m)
    assert sha(json.dumps(doc['files'],sort_keys=True).encode())==doc['sha256']
    for name,h in doc['files'].items():assert sha((path/name).read_bytes())==h
    import reader
    assert Path(reader.__file__).parent==path
    return doc['sha256']


def collect(p):
    import reader,keyaudit,substitution15,mr09
    from r024.ledger24 import fingerprint
    from r029 import join29
    from r044 import back44
    tr=p['round024']
    slots=p['structure']
    rows=p['fingering']['assignments']
    raw=keyaudit.decode(reader.verified44(p))
    assert keyaudit.scan(*raw)['passed'] and substitution15.verify(*raw,rows)
    assert raw[0]==sorted((r['tick'],r['end'],r['pitch'],r['track']) for r in rows)
    assert mr09.verify(p,raw)==p['mr09']['joined']
    physical=[]
    off_seam=[]
    for mark in sorted(back44.motions(p)):
        i,j,kind,k,x,y=mark
        t=round(960*slots[j]['t'])
        assert slots[i]['voicing'][k]==x and slots[j]['voicing'][k]==y
        end=any(r['track']==2 and r['pitch']==x and r['end']==t for r in rows)
        hit=any(r['track']==2 and r['pitch']==y and r['tick']==t for r in rows)
        if end and hit:physical.append([*mark,t])
        else:off_seam.append(dict(mark=mark,t=t,end=end,hit=hit))
    v=dict(midi=tr['sha256'],hands=fingerprint(rows),
           bass=fingerprint([n for n in rows if n['track']!=2]),clock=fingerprint(raw[1]),
           count=len(rows),marks=physical,off_seam=off_seam,omit=tr['omit'])
    binds=[]
    errors=[]
    for i,g in enumerate(p['voicelines']):
        incoming=g.get('prior')
        if not incoming:continue
        rank,pitch=incoming
        edge=round(slots[i]['t']*960)
        binds.append((i,rank,pitch))
        actual=slots[i]['voicing'][rank]
        heard=any(n['pitch']==pitch and n['tick']==edge and n['track']==2 for n in rows)
        if actual!=pitch or not heard:errors.append(dict(slot=i,rank=rank,pitch=pitch,guide=actual,heard=heard))
    failed=[]
    needed=join29.sevenths(p,None)
    for i,r in needed.items():
        try:join29.complete(p,{i:r},rows)
        except ValueError:failed.append(i)
    return dict(v,binds=binds,errors=errors,failed=failed,joins=len(needed),
                rehearsal=tr.get('rehearsal43',{}).get('mode'),back=bool(tr.get('back44')))


def main(path,tag):
    seed=init(path)
    import reader
    results={}
    for i in CASES:
        cfg=c.JOBS[i]['cfg']
        p=reader.chains(**cfg)
        v=collect(p)
        rec=c.CROSS[i]
        if tag=='original':
            assert rec['after']==v['midi'] and rec['hands']==v['hands']
        else:
            tr=p['round024']['rehearsal43']
            v.update(extended=bool(tr.get('lead46')),pinned=tr.get('pinned'),
                     bind_rejections=sum(r['reason']=='Changed gesture destination' for r in tr['refusals']))
        assert v['joins']==cfg['passes']
        results[str(i)]=v
        print(i,v['rehearsal'],len(v['binds']),v['errors'],v['failed'],v['midi']==rec['after'],v['off_seam'],v.get('extended'),flush=True)
        report=dict(seal=seed,script=sha(Path(__file__).read_bytes()),rows=results)
        (HERE/(tag+'.json')).write_text(json.dumps(report,indent=1)+'\n')


if __name__=='__main__':main(*sys.argv[1:])
