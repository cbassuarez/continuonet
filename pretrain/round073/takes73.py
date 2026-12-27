"""Supplement the original listening pairs with a return across two physical cuts."""
from pathlib import Path
from hashlib import sha256
import sys,os,json
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE/'hand'),str(HERE.parent/'round071/hand'),str(HERE.parent/'round072/hand')]
from strand72 import configs
from transfer71 import cases, GROUPS
from paired71 import TRIALS
from batch71 import pan,spec,earlier,base,bars,A,B,plan,jobs
V=sys.argv[1]
assert V in ('073','075')
L=HERE.parents[1]/'local'/('round'+V)
DEST=HERE.parent/('round'+V)
EXTENDED=('far','answer','space')
seal=spec(V)
folder=L/('takes-'+seal['source'])
folder.mkdir(parents=True,exist_ok=True)
earlier.init(V)
import reader,keyaudit,substitution15,mr09
sys.argv[1]=str(Path.cwd())
sys.path.insert(0,str(HERE.parent/'round029'))
from clock29 import append,export,verify
import record,acoustics11
from r024.ledger24 import fingerprint
def save(path,value):
    path.write_text(json.dumps(value,indent=1,default=lambda s:s.item(),allow_nan=False)+'\n')
def reading(p):
    sec=record.clock(p)[1]
    return dict(bass=[sec(t)for m,t,*_ in p['bass']],length=sec(p['length']),
        notes=[[n['m'],sec(n['on']),sec(n['end']),int(rank)]
            for n,rank in zip(p['actions'],acoustics11.registered(p),strict=True)])
def check(p):
    raw=reader.verified24(p)
    dec=keyaudit.decode(raw)
    assert keyaudit.scan(*dec)['passed']and substitution15.verify(*dec,p['fingering']['assignments'])
    assert mr09.verify(p,dec)==p['mr09']['joined']
    assert dec[0]==pan.keys(p['fingering']['assignments'])
    return raw
def physical(p):
    return p['round024']['join29']['after']
def pair(id,idx,seed,active):
    n,source,cue,mode=TRIALS[idx]
    first=plan(n,source)
    if active:first.update(stroke=dict(mode=mode,event=cue))
    second=dict(base(bars(A,B),1,seed),continuation={})
    req=[first,second]
    if idx==6 and seed==7390033:
        req=list(configs(active,752000,seed));n=16
    if idx==6 and seed in (754019,754036):
        from return73 import normalized
        with normalized(V,752001):
            req=list(configs(active,752001,seed));n=16
    take=dict(rounds=1,notes=[],bass=[],length=0)
    parts=[];input_hand=None;hands=[];seq=None
    for cfg in req:
        p=reader.chains(**dict(cfg,continuation=dict(cfg['continuation'],after=input_hand)))
        check(p)
        log=p['round024']['join29']
        assert log['before']==(input_hand and input_hand['digest'])
        cut=log['keep']
        if active and cut and not parts:assert p['round024']['strokes24']['applied']
        input_hand=physical(p)
        hands.append(input_hand)
        seq=append(seq,input_hand['body']['physical'],log['pause_ms'])
        event=reading(p);start=take['length']+log['pause_ms']/1000
        seconds=event['bass'][cut]if cut else event['length']
        take['bass'].extend(start+x for x in event['bass'][:cut])
        kept=[[m,start+a,start+min(seconds,b),r]for m,a,b,r in event['notes']if not cut or a<seconds-.01]
        assert len(kept)==log['notes']
        take['notes'].extend(kept)
        take['length']=start+seconds
        parts.append(dict(seed=p['seed'],keep=cut,pause=log['pause_ms'],source=log['source'],hand=input_hand['digest']))
    # The first and returning statements can have different lengths. Spell both out once.
    config=dict(second,passes=1,text=bars(*(req0['text']for req0 in req)),seed=source)
    del config['continuation']
    assert len(take['bass'])==n+9
    audit=verify(seq,take['notes'],take['length'])
    midi=export(folder/(id+'.mid'),p,seq)
    save(folder/(id+'-hands.json'),hands)
    target=p['voicelines'][cue]
    details=dict(seed=seed,first=source,sha256=midi,schedule=fingerprint(take),contacts=len(take['notes']),
                 seconds=take['length'],checks=audit,instrument='harpsichord',receiver=parts[-1]['source'],
                 response=p['round024'].get('response71'),evidence=target.get('return70'))
    return dict(config=config,take=take,requests=req,parts=parts),details,hands

def compare(id,idx,seed):
    n,source,cue,mode=TRIALS[idx]
    if id in EXTENDED:n=16
    cases2=[];ids=[]
    for flag in (0,1):
        prefix='075'if id in ('answer','space')else'073'
        tag='source-r'+prefix+'-'+id+('-moving'if flag else'-still')
        row,result,hands=pair(tag,idx,seed,flag)
        cases2.append((row,result,hands));ids.append(tag)
    x,y=cases2
    assert x[0]['config']==y[0]['config'] and x[0]['take']['bass']==y[0]['take']['bass']
    assert x[1]['receiver']!=y[1]['receiver']
    assert len(x[2])==len(y[2])==(3 if id in EXTENDED else 2)
    for part,(a,b)in enumerate(zip(x[2],y[2],strict=True)):
        ax,bx=[r['body']for r in (a,b)]
        for k in ('starts','last','owed','closed','stages','instrument'):assert ax[k]==bx[k]
        f,g=ax['physical'],bx['physical']
        assert ax['starts']==[0] and f['tempo']==g['tempo'] and f['cut']==g['cut']
        if part==1 and id in EXTENDED:
            assert f==g and ax['pulse72']['right']!=bx['pulse72']['right']
            assert ax['pulse72']['bass']==bx['pulse72']['bass']
            assert x[0]['parts'][1]['source']==y[0]['parts'][1]['source']
            continue
        def keep(body):
            notes=body['rows']
            times=sorted(v['tick']for v in notes if v['track']==0)
            return [v for v in notes if v['track']!=2 or v['tick']<times[cue]or (not part and v['tick']>=times[cue+1])]
        assert keep(f)==keep(g) and f['rows']!=g['rows']
    a,b=[row[1]['evidence']for row in cases2]
    assert a['input'][:20]==b['input'][:20]and [a['input'][-3],b['input'][-3]]==[0,1]
    assert a['activity'][1]==0 and b['activity'][1]==1 and a['events']==b['events']==n
    assert any((r[1]['response']or{}).get('status')=='played' for r in cases2)
    meta=dict(name=id,lag=n,cue=cue,event=n+cue,ids=ids,instrument='harpsichord')
    print(id, n, [row[1]['receiver'][:12]for row in cases2],flush=True)
    return dict(zip(ids,cases2)),meta
def ordinary(group):
    chosen=json.loads((HERE.parent/'round071/ordinary.json').read_bytes())['cases']['source-r071-'+group]
    cfg=dict(cases(group))[str(chosen['seed'])]
    p=reader.chains(**cfg)
    midi=check(p)
    take=reading(p);take['rounds']=1
    tag='source-r073-'+group
    (folder/(tag+'.mid')).write_bytes(midi)
    response=p['round024'].get('response71')
    position=response['event']if response else chosen['event']
    result=dict(seed=cfg['seed'],sha256=sha256(midi).hexdigest(),contacts=len(take['notes']),
          seconds=take['length'],events=len(take['bass']),instrument=cfg['instrument'],response=response,
          modifier=p['structure'][7]['degrees'][3],group=group,ordinary=True)
    assert result['modifier']==(1 if group=='key' else 11)
    summary=dict(name=group,ids=[tag],event=position,instrument=cfg['instrument'])
    print(group,chosen['seed'],result['sha256'][:12],flush=True)
    return {tag:(dict(config=cfg,take=take),result,None)},summary
def main():
    bank=dict(checkpoint=seal['checkpoint'],takes={})
    report=dict(checkpoint=seal['checkpoint'],cases={},memoryPairs=[],matched=[])
    studies=[('far',6,7390033),('eight',6,7390021),('sixteen',3,7360037),('quiet',3,7360000)]
    if V=='075':studies+=[('answer',6,754019),('space',6,754036)]
    for what in [*GROUPS,*studies]:
        rows,meta=ordinary(what) if type(what)is str else compare(*what)
        report['memoryPairs'].append(meta)
        for tag,(data,case,_)in rows.items():
            bank['takes'][tag]=data
            report['cases'][tag]=case
    save(folder/'source.json',bank)
    if V=='075':
        previous=json.loads((HERE/'takes.json').read_bytes())['cases']
        for k,old in previous.items():
            fresh=report['cases'][k]
            for key in ('seed','contacts','seconds','sha256','instrument','response','receiver'):
                assert fresh.get(key)==old.get(key),(k,key)
        report['matched']=list(previous)
    save(DEST/'takes.json',report)
if __name__=='__main__':main()
