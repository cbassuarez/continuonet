"""Four genuinely continued statements and two ordinary, reproducible single-pass figures."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from history106 import *
def cycle(i,realize,history):
    take=dict(rounds=len(seeds),notes=[],bass=[],length=0)
    after=None
    pieces=[]
    for stage,both in enumerate(seeds):
        c=continued(dict(score,seed=both[i]),after)
        response=json.loads(realize(json.dumps(c)))
        link=response['join29']
        after=link['after']
        assert response['sha256']==history['stages'][stage]['readings'][i]['midi']
        # Same pause, preview and clipping as appendReading and Performance.add in the site.
        pause=link['pause_ms']/1000
        cut=response['bass'][8]
        assert link['keep']==8 and not after['body']['closed']
        origin=take['length']+pause
        take['bass'].extend(origin+t for t in response['bass'][:8])
        keys=[[m,origin+a,origin+min(b,cut),rank]for m,a,b,rank in sorted(response['notes'],key=lambda x:x[1])
               if a<cut-.01]
        assert len(keys)==len(after['body']['physical']['rows'])
        take['notes'].extend(keys)
        take['length']=origin+cut
        pieces.append(response['sha256'])
    return dict(score,passes=len(seeds),seed=seeds[0][i]),take,pan.fp(pieces)
def build(v):
    target='106'
    spec=run.init(v)
    import reader
    history=json.loads((D/'history.json').read_bytes())
    realize,sha=adapter()
    assert history['adapter']==sha
    bank=dict(checkpoint=spec['checkpoint'],takes={})
    doc=dict(checkpoint=spec['checkpoint'],matched=[],cases={})
    def add(name,c,take,digest,ordinary,proof):
        ident='source-r106-'+name
        row=dict(label=name,ordinary=ordinary,instrument=c['instrument'],seed=c['seed'],
            events=len(take['bass']),contacts=len(take['notes']),sha256=digest,seconds=take['length'],**proof)
        doc['cases'][ident]=row
        bank['takes'][ident]=dict(config=c,take=take)
        print(name,len(take['notes']),round(take['length'],2),flush=True)
    for tag,c,m in read('106'):
        name={926152:'folia',437016:'italian'}.get(c['seed'])
        if not name or tag[2]!='plain' or tag[0]=='Chaconne':continue
        p=reader.chains(**c)
        old=verify(p,c)
        proof={}
        if v==target:
            assert m==audit(p,c)
            proof=dict(runs=m['runs'],attacks=m['n'],bridge=m['sounded'])
        take=dict(reading(p),rounds=1)
        keys=[n for n in take['notes']if n[0]>=54 and n[1]<1.55]
        if v==target:proof['witness']=keys[:4]
        add(name,c,take,old['midi'],True,proof)
    assert len(bank['takes'])==2
    if v==target:
        for i,name in enumerate(('early','late')):
            c,take,digest=cycle(i,realize,history)
            add(name,c,take,digest,False,dict(seeds=[s[i]for s in seeds],at=take['bass'][24]))
    folder=L/('takes-'+spec['source']);folder.mkdir(exist_ok=True)
    save(folder/'source.json',bank);save(D/('takes.json'if v==target else'before.json'),doc)
if __name__=='__main__':build(sys.argv[1])
