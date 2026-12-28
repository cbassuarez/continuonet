"""Compare recovery of a failed organ or harpsichord hand, and leave legal controls alone."""
from collections import Counter
from contextlib import contextmanager
from pathlib import Path
from hashlib import sha256
from types import SimpleNamespace
from unittest.mock import patch
import os,json,sys,tempfile
D=Path(__file__).resolve().parent
P=D.parent
L=P.parent/'local'/D.name
sys.path.insert(0,str(D))
import build

TEST=[
 ('green','A','4/4','E3:4-3*4 | C#3:6*2 D3*2 | E3*4 | F#3:65*4'),
 ('arc','Bb','3/2','Bb2*6 | F3*3 G3:65*3 | F3:4-3*6 | D3:6*6 | C3*3 F3*3'),
 ('ledge','C','2/2','C3*4 | E3:6*2 F3*2 | A2:65*4 | G2:54-53*4 | C3*4'),
 ('span','F','2/4','C3*1 F3*1 | Bb2*2 | D3:6-5*2 | C3:4-3*2 | A2:6*1 Bb2*1'),
 ('step','G','6/8','G2*3 | D3*1.5 E3:65*1.5 | D3:54-53*3 | B2:6*3 | C3*1.5 D3*1.5'),
 ('fall','Am','3/4','C3*3 | F3:65*3 | E3:4-#*3 | A2*2 B2:6*1 | C3*3'),
 ('sleep','Dm','4/4','D3*4 | C3:6*2 Bb2:65*2 | A2:4-#*4 | F2:6*4 | G2*2 A2:#*2'),
 ('reach','Ab','3/4','Ab2*3 | Bb2*3 | F3:65*3 | Eb3:4-3*3 | C3:6*1 Db3*2'),
 ('climb','G','3/4','G2*3 | A2*3 | G2:753*3 | D3:4-3*3 | G2*3'),
 ('bright','C','4/4','G3*2 E3:6*2 | C3*4 | F3*4 | G3:4-3*4 | C3*4'),
 ('plain','D','3/4','D3:53*3 | G2*3 | B2:6*3 | A2:53*3 | D3*3'),
 ('plain6','F','2/4','C3*2 | Bb2:6*2 | A2:63*2 | D3*1 G2*1 | C3*2')]

def exercises():
    for i,(tag,key,meter,text)in enumerate(TEST):
        for j,(inst,amount,passes)in enumerate((('organ',1.,3),('harpsichord',.75,1),('harpsichord',1.,2))):
            yield tag+'-'+str(j),dict(instrument=inst,passes=passes,seed=1442000+i*5+j,
                       key=key,text=text,meter=meter,bpm=(69,81,96)[j],school=('continuo','couperin','diruta')[j],
                       style='air',florid=amount,timing='micro',closing='key')

def digest(b):return sha256(b).hexdigest()
def store(k):return json.loads((P/'release_preparation'/'study167.json').read_bytes())[k]

@contextmanager
def source(v):
    L.mkdir(parents=True,exist_ok=True)
    prior=Path.cwd()
    with tempfile.TemporaryDirectory(dir=L)as tmp:
        if v=='draft':
            folder=Path(tmp)
            build.stage(folder)
            pin=digest(json.dumps(build.hashes(folder),sort_keys=True).encode())
        else:
            doc=json.loads((P/('round'+v)/'candidate.json').read_bytes())
            folder=L.parent/('round'+v)/doc['source']
            pin=doc['after_sha256']
            assert digest(folder.with_suffix('.zip').read_bytes())==pin
            files=json.loads((folder/('r'+v)/'manifest.json').read_bytes())['files']
            for path,expected in files.items():assert digest((folder/path).read_bytes())==expected
        os.chdir(folder)
        sys.path.insert(0,str(folder))
        try:yield pin
        finally:os.chdir(prior)

def independently(p,midi):
    import keyaudit,assess10,substitution15,sonority9,voices
    notes,tempo,ppq=keyaudit.decode(midi)
    assert ppq==960 and keyaudit.scan(notes,tempo,ppq)['passed']
    assert substitution15.verify(notes,tempo,ppq,p['fingering']['assignments'])
    assess10.validate(midi,p)
    summary=sonority9.analyze(midi,p)['summary']
    assert not any(summary[k]for k in ('missing','hard','unresolved','unprepared'))
    slots=[SimpleNamespace(**s)for s in p['structure']]
    path=[s.voicing for s in slots]
    cp=voices.audit(slots,path)
    assert not cp['unprepared']and not cp['parallels']
    held=[]
    for j,k,pc,dest,rank in cp['required_motion']:
        if not j or pc!=slots[j].degrees.get(4)or dest!=slots[k].degrees.get(3):continue
        if pc not in sonority9._allowed(slots[j-1]):continue
        x=path[j][rank];z=path[k][rank]
        t=round(slots[j].t*ppq);u=round(slots[k].t*ppq)
        start,=[a for a,b,m,h in notes if h==2 and m==x and a<t and b==u]
        assert path[j-1][rank]==x and x-z in (1,2)
        assert not any(t<=a<u and m==x and h==2 for a,b,m,h in notes)
        assert sum(a==u and m==z and h==2 for a,b,m,h in notes)==1
        dyad=len(set(path[j]))==2
        if dyad:
            y,=set(path[j])-{x}
            assert y%12==slots[j].degrees[5]
            assert sum(a<u<b and m==y and h==2 for a,b,m,h in notes)==1
        held.append([j,rank,start,t,u,x,z,dyad])
    return held,len(notes)

def read(v,config):
    import reader
    from contextlib import nullcontext
    alternatives=[]
    if v=='167':context=nullcontext()
    else:
        from r172 import prepare172
        f=prepare172.path
        def count(*args,**kw):
            alternatives.append(prepare172._mode.get())
            return f(*args,**kw)
        context=patch.object(prepare172,'path',count)
    with context:
        try:p=reader.chains(**config)
        except reader.NoReading as err:
            return dict(refused=True,trial=alternatives,stage=err.args[1][0]['stage']if len(err.args)>1 else '')
    assert p['seed']==config['seed']
    midi=reader.verified24(p)
    assert reader.performance(p)['midi']==digest(midi)
    held,n=independently(p,midi)
    if alternatives:
        assert held and prepare172.prove(p)==len(held)
    return dict(midi=digest(midi),held=held,trial=alternatives,contacts=n,
              grips=[list(q['voicing'])for q in p['structure']],bass=p['bass'])

def run(v,kind):
    cases=store('cases')
    assert store('archive')==build.PIN
    bank={name:r['setup']for name,r in cases.items()} if kind=='fixed' else dict(exercises())
    result={}
    with source(v)as identity:
        for tag,config in bank.items():
            z=read(v,config)
            result[tag]=z
            print(tag,z.get('midi','refused')[:8],len(z.get('held',[])),dict(Counter(z['trial'])),flush=True)
    out=dict(reader=identity,inputs=digest(json.dumps(bank,sort_keys=True).encode()),rows=result)
    (L/f'{kind}-{v}.json').write_text(json.dumps(out)+'\n')
    return out

def compare(kind,v):
    def data(s):return json.loads((L/f'{kind}-{s}.json').read_bytes())
    a,b=data('167'),data(v)
    assert a['inputs']==b['inputs'] and a['rows'].keys()==b['rows'].keys()
    counts=Counter();by={}
    for name,x in a['rows'].items():
        y=b['rows'][name];counts.update(requests=1)
        if 'midi'in x:
            assert not y['trial']and 'midi'in y
            assert x['bass']==y['bass']
            code='preserved'if x['midi']==y['midi']else 'otherChange'
        elif 'midi'in y:
            code='recovered'
            assert y['trial']
            counts.update(holds=len(y['held']),dyads=sum(t[-1]for t in y['held']),contacts=y['contacts'])
        else:code='refused'
        counts.update([code])
        item=by[name]=dict(status=code,trial=y['trial'],midi=y.get('midi'))
        if kind=='fixed':
            old=store('cases')[name]
            if old['result']=='unchanged':assert code=='preserved'and x['midi']==old['midi']
            if old['result']=='recovered':assert code=='recovered'
            if 'initial'in old and 'midi'in y:
                initial=old['initial'][0]['path']
                counts.update(initial=len(initial),displaced=sum(t!=u for t,u in zip(initial,y['grips'],strict=True)))
    print(kind,counts)
    return dict(archive=b['reader'],inputs=b['inputs'],totals=counts,cases=by)

if __name__=='__main__':
    v,kind=sys.argv[1:3]
    if kind=='compare':
        summary={name:compare(name,v)for name in ('fixed','new')}
        if v=='172':(D/'suspensions.json').write_text(json.dumps(summary,indent=1)+'\n')
    else:run(v,kind)
