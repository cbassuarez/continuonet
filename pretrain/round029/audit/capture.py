"""Capture the reference and continuation sources. The only public entry is reader.chains."""
from pathlib import Path
from hashlib import sha256
import gzip,json,os,sys

HERE=Path(__file__).resolve().parent
OLD=HERE.parents[1]/'round028'
OUT=HERE.parents[2]/'local/round029/audit'
LOCK='50a1d5753fc6a758a937ed8f7b81be9e5534d24473ef6b92f23d2aad19daf77e'
LIVE='da9a8f25eacd5e9c1bbc1f4a88922e8a07f8cc2a37803002f474a92be42a5382'
if not __debug__:
    raise RuntimeError('Enable assertions')


def read(path,digest=None):
    raw=path.read_bytes()
    if digest:
        assert sha256(raw).hexdigest()==digest
    return json.loads(raw)


def samples():
    items=read(OLD/'stream/frozen.json',LOCK)['items']
    for key,source in read(OLD/'live.json',LIVE)['scores'].items():
        a,b=[dict(w['config']) for w in source['winners']]
        for row in (a,b):
            assert not row.pop('silent')
            row.pop('tries')
        items.append(dict(name='page-'+key,first=a,second=b))
    return items


def encoded(obj):
    return json.dumps(obj,sort_keys=True,allow_nan=False,separators=(',',':'),default=lambda v:v.item()).encode()


def digest(obj):
    return sha256(encoded(obj)).hexdigest()


def load():
    player=Path(sys.argv[1]).resolve()
    m=read(player/'r029/manifest.json')
    assert m['entry']=='reader.round029' and m['sha256']==sha256(json.dumps(m['files'],sort_keys=True).encode()).hexdigest()
    assert all(sha256((player/k).read_bytes()).hexdigest()==v for k,v in m['files'].items())
    sys.path.insert(0,str(player))
    os.chdir(player)
    import reader
    assert reader.chains is reader.round029 and Path(reader.__file__)==player/'reader.py'
    OUT.mkdir(exist_ok=True,parents=True)
    return m['sha256'],OUT/(m['sha256'][:12]+'-capture.json.gz')


def one(cfg,kw):
    import reader,keyaudit,substitution15
    try:
        p=reader.chains(**cfg,**kw)
    except reader.NoReading as exc:
        return dict(failure=exc.args[1])
    assert p['seed']==cfg['seed'] and p['key']==cfg['key']
    raw=reader.verified29(p)
    d=keyaudit.decode(raw)
    notes,t,q=d
    assert q==960 and keyaudit.scan(*d)['passed'] and substitution15.verify(*d,p['fingering']['assignments'])
    view=reader.performance(p)
    trace=p['round024']
    midi=sha256(raw).hexdigest()
    assert view['midi']==trace['sha256']==midi
    events=sorted((round(n['on']*q),round(n['end']*q),n['m'],2 if n['hand']=='R' else 0 if n['bass'] else 1)
                  for n in p['actions'])
    assert notes==events
    return dict(midi=midi,notes=notes,tempo=t,raw_assignments=p['fingering']['assignments'],
                join=trace.get('join29'),approaches=[{k:v[k] for k in ('degree','event','faults','slot')}
                    for v in trace['details']['approaches']],
                structure=p['structure'],bass=p['bass'],length=p['length'],registration=p['registration'],
                key=p['key'],instrument=p['instrument'],seed=p['seed'],meter=p['meter'],
                voices=[{k:v.get(k) for k in ('action','rank','keys','voices')} for v in p['voicelines']],
                cadences=p['cadential']['cadences'],counterpoint=p['counterpoint'],
                proof=[[n['start'],n['stop'],n['pitch'],n['track'],n['line']['voices'],n['line']['role']]
                       for n in view['contacts']],summary=view['summary']['physical'])


def capture():
    player,path=load()
    output=[]
    for i,item in enumerate(samples()):
        a,b=item['first'],item['second']
        keep=a['passes']*len(a['text'].replace('|',' ').split())
        first=one(a,{})
        reference=one(b,{})
        base=one(a,dict(continuation=dict(after=None,keep=keep)))
        candidate=None
        if 'failure' not in base:
            token=base['join']['after']
            before=encoded(token)
            candidate=one(b,dict(continuation=dict(after=token,keep=None)))
            assert encoded(token)==before
        output.append(dict(index=i,name=item['name'],keep=keep,first=first,reference=reference,
                           base=base,candidate=candidate))
        info=(candidate or {}).get('join',{})
        print(i,item['name'],info.get('mode'),info.get('pause_ms'),flush=True)
    path.write_bytes(gzip.compress(encoded(dict(player=player,source=LOCK,live=LIVE,rows=output)),mtime=0))


if __name__=='__main__':
    capture()
