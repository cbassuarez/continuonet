"""Replay only the 208 ordinary calls and 720 matched dance calls on the sealed R036 reader."""
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','VECLIB_MAXIMUM_THREADS'):
    os.environ[key]='1'
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
OUT=ROOT/'local/round036/ordinary'
R033=HERE.parents[1]/'round033'
R034=HERE.parents[1]/'round034'
PLAYER=ROOT/'local/round036/player-cda27cae649a'
sys.path[:0]=[str(R033/'behavior'),str(R033/'recognize')]
import stock
import run as dance

def file(path):
    with path.open('rb') as fp:
        h=sha256()
        while data:=fp.read(65536):h.update(data)
    return h.hexdigest()

def setup():
    if not __debug__:raise ValueError('Enable assertions')
    assert file(R034/'ordinary.json')=='06bc3b033bd1f99018fcfe8634c67fd62d3e9b6a1760e4fdcc9c8276701e83f5'
    assert file(R034/'dance.json')=='eaf7ddaac227748939848771d7eec55c5910b65fd6cfc1e6d8b8e59755bbc01e'
    assert file(Path(stock.__file__))=='7035ed5bc3686be5c26cdee9df1d0c9165e88e91ea1fcec4795360b7b01b1539'
    target=dance.pins(PLAYER,True)
    assert target['archive']=='1381c4849d4257bfe8f5f8aafb67e65f43bcc8429a8dae0976a691e6e0ebc8c6'
    source=json.loads((R034/'ordinary.json').read_bytes())
    held=json.loads((R034/'dance.json').read_bytes())
    assert source['archive']==held['current']['archive']
    assert source['counts']==dict(same=196,recovered=12)
    assert held['attempted']==720 and held['changed']==[]
    assert all(held['current'][k]==target[k]==held['baseline'][k] for k in ('plan','panel','replay','dance'))
    dance.init(PLAYER)
    import reader
    assert reader.chains is reader.round036 is reader.round034 and reader.verified36 is reader.verified24
    OUT.mkdir(exist_ok=True,parents=True)
    return dict(archive=target['archive'],checkpoint=target['checkpoint'],source=source['archive'],
                script=file(Path(__file__))),source,held

def metadata(p,cfg,decoded,midi):
    """Reconstruct the saved stock fields from this one verified delivery."""
    import priority
    notes,tempo,q=decoded
    right=[(t,u,m) for t,u,m,h in notes if h==2]
    left=[(t,u,m,h) for t,u,m,h in notes if h!=2]
    sig=p.get('time_signature',[int(p['meter']),4])
    meter='/'.join(map(str,sig))
    slots=[]
    for i,(s,r) in enumerate(zip(p['structure'],p['voicelines'],strict=True)):
        assert i==r['slot']
        start,end=round(s['t']*q),round((s['t']+s['d'])*q)
        upper=[n for n in right if start<=n[0]<end]
        pos=priority.position(meter,s['beat'])
        params={str(t['head']):dict(delta=t['tilt'],n=len(t['ranks']),k=t['chosen'],pr=t['probabilities'])
                for t in r.get('priority05',())}
        slots.append(dict(i=i,tick=start,beat=s['beat'],pulse=pos['pulse'],phase=pos['phase'],
                          family=r.get('family'),label=r.get('type'),path=r['action'],entry=r.get('entry14'),
                          pr=r.get('entry_probs'),priority=params,diag=r.get('diag33'),
                          heard=r.get('heard20',{}).get('activity'),n=len(upper),
                          attack=sorted(t for t,u,m in upper),pitch=sorted(m for t,u,m in upper),
                          u=stock.digest(upper)))
    info=p['round024']
    fingers=p['fingering']['assignments']
    return dict(cfg=cfg,style=p['mr06']['style'],meter=meter,midi=midi,upper=stock.digest(right),
                left=stock.digest(left),tempo=stock.digest(tempo),notes=stock.digest(notes),
                upper_pitch=stock.digest(sorted(m for t,u,m in right)),right=len(right),
                upper_attacks=stock.digest(sorted(t for t,u,m in right)),assignment=stock.digest(fingers),
                omission=info['omit'],allocation=info['allocation'],slots=slots,
                registration=stock.digest(p['registration']),bar=info.get('bar25'),clock=tempo,
                bass=left,fingers=fingers)

def ordinary(pins,source):
    import reader,keyaudit,substitution15,mr09,priority
    prior=stock.OUT/'stock.jsonl'
    assert file(prior)==source['source']
    recovered={r['id']:r for r in source['cases']}
    assert len(recovered)==12
    ledger=OUT/'ordinary.jsonl'
    counts=Counter()
    differences=[]
    with prior.open('rb') as old,ledger.open('wb') as records:
        for i,(cfg,raw) in enumerate(zip(stock.jobs(),old,strict=True)):
            ref=json.loads(raw)
            assert cfg==ref['cfg'] and ('decline' in ref)==(i in recovered)
            if i in recovered:assert cfg==recovered[i]['config']
            expected=recovered.get(i,ref)
            counts['attempts']+=1
            try:p=reader.chains(**cfg)
            except reader.NoReading as e:
                differences.append(dict(index=i,decline=str(e)[:640]))
                continue
            data=reader.verified36(p)
            decoded=keyaudit.decode(data)
            assert decoded[2]==960 and keyaudit.scan(*decoded)['passed']
            assert substitution15.verify(*decoded,p['fingering']['assignments'])
            assert mr09.verify(p,decoded)==p['mr09']['joined']
            status=p['round024']
            assert status['model']=='R036' and status['style']==cfg['style'] and status['school']==cfg['school']
            assert p['seed']==cfg['seed'] and p['instrument']==cfg['instrument']
            assert p['mr06']['style']==priority.dance(cfg['style'])
            midi=sha256(data).hexdigest()
            fingers=stock.digest(p['fingering']['assignments'])
            if i in recovered:
                actual=dict(id=i,config=cfg,midi=midi,prior=None,fingers=fingers,key_count=len(decoded[0]),
                            signs=p['mr09']['signs'],joins=len(p['mr09']['joined']),retries=len(p['fingering']['retries']))
                counts['recovered_metadata']+=stock.digest(expected)==stock.digest(actual)
            else:
                actual=metadata(p,cfg,decoded,midi)
                counts['stock_metadata']+=stock.digest(expected)==stock.digest(actual)
            pair=midi==expected['midi'] and fingers==expected['fingers' if i in recovered else 'assignment']
            counts['pairs']+=pair
            counts['notes']+=len(decoded[0])
            counts['mr09_signs']+=len(p['mr09']['signs'])
            counts['mr09_joins']+=len(p['mr09']['joined'])
            counts['earlier']+=bool(status.get('ground28',{}).get('earlier'))
            if not pair or stock.digest(expected)!=stock.digest(actual):
                fields=sorted(k for k in expected.keys()|actual.keys() if stock.digest(expected.get(k))!=stock.digest(actual.get(k)))
                differences.append(dict(index=i,fields=fields,paired=pair))
            records.write(dance.encode(dict(index=i,midi=midi,fingers=fingers,metadata=stock.digest(actual)))+b'\n')
            if (i+1)%32==0:
                records.flush()
                print('ordinary',i+1,dict(counts),len(differences),'changes',flush=True)
    report=dict(pins=dict(pins,stock=file(prior),stock_script=file(Path(stock.__file__)),
                          ordinary=file(R034/'ordinary.json'),ledger=file(ledger)),
                counts=counts,differences=differences)
    (HERE/'ordinary.json').write_text(json.dumps(report,indent=1)+'\n')
    print('ordinary',dict(counts),len(differences),'changes',flush=True)
    return report

def dances(pins,held):
    source=dance.OUT/'646faf48671a-dance.jsonl'
    assert file(source)==held['baseline']['observations']
    counts=Counter()
    differences=[]
    ledger=OUT/'dance.jsonl'
    with source.open('rb') as old,ledger.open('wb') as records:
        header=json.loads(next(old))
        assert all(held['baseline'][k]==v for k,v in header.items())
        for i,(task,line) in enumerate(zip(dance.jobs(True),old,strict=True)):
            ref=json.loads(line)
            actual=dance.replay(task)
            assert all(ref[k]==actual[k] for k in ('clock','line','common','input'))
            clock=actual['clock']
            for group in ('rows','checks'):
                assert ref[group].keys()==actual[group].keys()
                for name,r in actual[group].items():
                    counts[group]+=1
                    counts[clock]+=1
                    before=ref[group][name]
                    assert 'midi' in before
                    if dance.encode(r)!=dance.encode(before):
                        differences.append(dict(index=i,style=name,group=group,prior=before['midi'],
                          midi=r.get('midi'),decline=r.get('declined'),
                          fields=sorted(k for k in r.keys()|before.keys() if r.get(k)!=before.get(k))))
            if actual['checks']:
                # dance.replay calls and verifies the first style twice for these blocks.
                counts['repeats']+=1
                counts[clock]+=1
            counts['groups']+=1
            records.write(dance.encode(dict(index=i,delivery=stock.digest(actual)))+b'\n')
            if (i+1)%24==0:
                records.flush()
                print('dance',i+1,dict(counts),len(differences),'changes',flush=True)
    report=dict(pins=dict(pins,evidence=file(R034/'dance.json'),baseline=held['baseline'],ledger=file(ledger)),
                counts=counts,differences=differences)
    (HERE/'dance.json').write_text(json.dumps(report,indent=1)+'\n')
    return report

if __name__=='__main__':
    pins,source,held=setup()
    a=ordinary(pins,source)
    b=dances(pins,held)
    assert not a['differences'] and not b['differences']
    assert a['counts']['attempts']==a['counts']['pairs']==208
    assert a['counts']['stock_metadata']==196 and a['counts']['recovered_metadata']==12
    assert b['counts']==dict(rows=672,checks=40,repeats=8,groups=192,fixed=360,ordinary=360)
