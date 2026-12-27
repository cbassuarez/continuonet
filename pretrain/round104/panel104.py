"""Native plus shared adapter tests of the actually delivered left hand."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
from unittest.mock import patch
from copy import deepcopy
import sys,gzip,json
D=Path(__file__).resolve().parent
ROOT=D.parents[1]
L=ROOT/'local'/D.name
sys.path[:0]=[str(D.parent/'round103'),str(D.parent/'round089'),str(ROOT/'dev')]
from grounds103 import presets,cases,continued,observations,run,pan
from takes89 import reading,save
import sequence
SOURCE=ROOT.parent/'cbassuarez.github.io/public/labs/continuonet/bridge.py'
def adapter():
    env={}
    code=sequence.bridge(SOURCE.read_bytes())
    assert code.count(b'reader.chains(')==1
    exec(compile(code,'bridge.py','exec'),env)
    return env['realize'],sha256(code).hexdigest()
def fresh():
    for (name,j,phase),c in cases(11,17):
        for amount in [.5,.75,1.]:
            yield (name,j,phase,amount),dict(c,seed=c['seed']-600000,florid=amount)
    fol=dict(presets())['Follia']
    g=dict(text='G2*2 G2*4 | G2*2 D3*4 | E3*2 B2*4 | C3*2 D3*4',finish='G2*6',meter='3/2',key='G',style='chaconne')
    for name,score,bpm in [('Folia',fol,82),('Chaconne',g,164)]:
        for i in range(12):
            c=dict(score,passes=1,bpm=bpm,school='santamaria'if name=='Folia'else'diruta',
                seed=926145+i,instrument='harpsichord',florid=1.,timing='auto',closing='key')
            for mode in ('plain','open'):
                yield (name,i,mode,1.),(c if mode=='plain' else continued(c))
    for (name,j,phase),c in cases(17,18):
        for mode in ('organ','off','multiple'):
            f=dict(c,seed=c['seed']-600000)
            if mode=='organ':f['instrument']='organ'
            if mode=='off':f['florid']=0
            if mode=='multiple':
                f['passes']=3
                if phase=='open':f=continued(f)
            yield (name+' '+mode,j,phase,f['florid']),f
def verify(p,c):
    import reader,keyaudit,mr09,substitution15
    from r024 import ledger24
    from r029 import join29
    raw=reader.verified24(p)
    ns,tempo,ppq=d=keyaudit.decode(raw)
    clock=keyaudit.clock(tempo)
    ms=lambda t:clock(t)/960000
    hands=p['fingering']['assignments']
    assert keyaudit.scan(*d)['passed']and ppq==960 and substitution15.verify(*d,hands)
    assert pan.keys(hands)==ns and mr09.verify(p,d)==p['mr09']['joined']
    doc=reader.performance(p)
    assert doc['midi']==sha256(raw).hexdigest()
    assert sorted((z['start'],z['stop'],z['pitch'],z['track'])for z in doc['contacts'])==ns
    assert not any(doc['summary']['physical'][k]for k in ('missing','unresolved_exact'))
    trace=p['round024']
    assert trace['school']==c['school'] and trace['florid']==c['florid']
    turns=trace.get('bass104',[])
    join=trace.get('join29')
    if join:
        assert join['after']['digest']==ledger24.fingerprint(join['after']['body'])
        if join['keep']:join29.state_of(join['after'])
    if c['florid']<=.5 or c['instrument']=='organ':assert not turns
    placed=[]
    for z in turns:
        j=z['event']
        m,t,duration,_=p['bass'][j]
        (lo,off,principal),(mid,release,neighbor),(back,end,restored)=z['notes']
        a,b,r=z['fingers']
        assert principal==restored==m>=48 and t*960==lo and neighbor>=47
        assert lo<off<mid<release<back<end and abs(neighbor-m)in (1,2)
        assert (a-b)*(neighbor-m)>0 and abs(a-b)==1 and a==r
        assert all(abs(p['bass'][k][0]-m)>1 and p['bass'][k][0]!=neighbor for k in (j-1,j+1))
        assert (end-back)/(end-lo)>=.549 and ms(end)-ms(back)>=308
        assert all((u,v,k,track) in ns for (u,v,k),track in zip(z['notes'],(0,1,1)))
        if join:
            body=join['after']['body'];origin=body['starts'][-1]
            assert j<(join['keep'] or len(p['bass']))
            for (u,v,k),f,track in zip(z['notes'],z['fingers'],(0,1,1)):
                assert any(row['tick']==u+origin and row['end']==v+origin and row['pitch']==k and
                    row['finger']==f and row['hand']=='L' and row['track']==track for row in body['physical']['rows'])
        placed.append(dict(z,onset=ms(lo)/1000,gaps=[ms(mid)-ms(lo),ms(back)-ms(mid)],tail=ms(end)-ms(back)))
    assert all(v['event']-u['event']>=8 for u,v in zip(turns,turns[1:]))
    assert len(turns)<=c['passes']
    return dict(midi=doc['midi'],turns=placed,contacts=len(ns),bass=len(p['bass']),clock=pan.fp(tempo),
        right=pan.fp([r for r in hands if r['hand']=='R']),signature=pan.fp(p['bass']),
        notes=pan.fp([n for n in ns if n[-1]==2]),join=join['keep'] if join else None)
def collect(v):
    spec=run.init(v);import reader
    assert getattr(reader,'round'+v)is reader.chains
    realize,bridge=adapter()
    out=[];tally=Counter();root=reader.chains
    for i,(tag,c)in enumerate(fresh()):
        seen=[]
        def watch(*a,**kw):
            p=root(*a,**kw);seen.append(p);return p
        with patch.object(reader,'chains',watch):response=json.loads(realize(json.dumps(c)))
        if 'error'in response:
            out.append([tag,dict(failed=response['error'])])
            tally['failed']+=1
        else:
            p,=seen;result=verify(p,c)
            assert result['midi']==response['sha256'] and response['seed']==c['seed']
            assert len(response['notes'])==result['contacts']
            for name,values in reading(p).items():
                if name=='length':assert abs(response[name]-values)<1.e-7
                elif name=='notes':assert max(abs(v-w)for a,b in zip(response[name],values,strict=True)for v,w in zip(a,b,strict=True))<1.e-7
            out.append([tag,result])
            tally['read']+=1;tally['turns']+=len(result['turns'])
        if i%32==31:print(i,v,tally,flush=True)
    run.write(L/(v+'-fresh.json.gz'),dict(archive=spec['after_sha256'],bridge=bridge,requests=pan.fp(list(fresh())),rows=out))
def read(v):
    m=json.loads(gzip.decompress((L/(v+'-fresh.json.gz')).read_bytes()))
    assert m['archive']==json.loads((D.parent/('round'+v)/'candidate.json').read_text())['after_sha256']
    assert m['requests']==pan.fp(list(fresh())) and m['bridge']==adapter()[1]
    for (key,c),(tag,p)in zip(fresh(),m['rows'],strict=True):
        assert list(key)==tag
        yield key,c,p
if __name__=='__main__':collect(sys.argv[1])
