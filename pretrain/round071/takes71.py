"""Make real committed 8- and 16-attack comparisons and an ordinary displaced phrase."""
from pathlib import Path
from hashlib import sha256
import sys,os,json
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/'hand'))
from paired71 import TRIALS
from batch71 import pan,spec,earlier,base,bars,A,B,plan,jobs
L=HERE.parents[1]/'local/round071'
V=sys.argv[1]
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
    take=dict(rounds=1,notes=[],bass=[],length=0)
    parts=[];input_hand=None;hands=[];seq=None
    for cfg in req:
        p=reader.chains(**dict(cfg,continuation=dict(cfg['continuation'],after=input_hand)))
        check(p)
        log=p['round024']['join29']
        assert log['before']==(input_hand and input_hand['digest'])
        cut=log['keep']
        if active and cut:assert p['round024']['strokes24']['applied']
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
    config=dict(second,passes=1,text=bars(first['text'],second['text']),seed=source)
    del config['continuation']
    assert len(take['bass'])==n+9
    audit=verify(seq,take['notes'],take['length'])
    midi=export(folder/(id+'.mid'),p,seq)
    save(folder/(id+'-hands.json'),hands)
    target=p['voicelines'][cue]
    keys=lambda rows:sorted((r['tick'],r['end'],r['pitch'],r['track'],r['finger'])for r in rows)
    details=dict(seed=seed,first=source,sha256=midi,schedule=fingerprint(take),contacts=len(take['notes']),
                 seconds=take['length'],checks=audit,instrument='harpsichord',receiver=parts[-1]['source'],
                 response=p['round024'].get('response71'),evidence=target.get('return70'))
    return dict(config=config,take=take,requests=req,parts=parts),details,hands

def compare(hands,n,cue):
    def narrow(hand,j):
        q=hand['body']['physical']
        times=sorted(v['tick']for v in q['rows']if v['track']==0)
        return [v for v in q['rows']if v['track']!=2 or (not times[cue]<=v['tick']<times[cue+1] if not j else v['tick']<times[cue])]
    for j,(a,b) in enumerate(zip(*hands,strict=True)):
        assert a['body']['physical']['tempo']==b['body']['physical']['tempo']
        assert narrow(a,j)==narrow(b,j)
        assert a['body']['physical']['rows']!=b['body']['physical']['rows'] or j==1 and V=='069'
    a,b=[h[0]['body']['physical']for h in hands]
    assert len([n for n in a['rows']if n['track']==0])==n
def main():
    bank=dict(checkpoint=seal['checkpoint'],takes={})
    report=dict(checkpoint=seal['checkpoint'],cases={},memoryPairs=[],matched=[])
    for name,idx,seed in [('eight',6,7390021),('sixteen',3,7360037),('quiet',3,7360000)]:
        n,source,cue,mode=TRIALS[idx]
        ids=[];hands=[];details=[]
        for active in (False,True):
            id='source-r071-'+name+('-moving'if active else'-still')
            row,info,h=pair(id,idx,seed,active)
            ids.append(id);hands.append(h);details.append(info)
            bank['takes'][id]=row
            report['cases'][id]=info
        compare(hands,n,cue)
        a,b=details
        print(name,n,a['receiver'][:10],b['receiver'][:10],flush=True)
        if V=='071':
            x,y=[j['evidence']for j in details]
            assert x['input'][:20]==y['input'][:20]and x['input'][-3]==0 and y['input'][-3]==1
            assert x['activity'][1]==0 and y['activity'][1]==1 and x['events']==y['events']==n
            assert a['receiver']!=b['receiver']
            old=json.loads((HERE/'before.json').read_bytes())['cases']
            ids0=[old[k]['receiver']for k in ids]
            assert len(set(ids0))==1 and ids0[0] in (a['receiver'],b['receiver'])
        report['memoryPairs'].append(dict(name=name,lag=n,cue=cue,event=n+cue,ids=ids,instrument='harpsichord'))
    cfg=dict(next(v for tag,v in jobs('shift')if tag=='7302006'))
    p=reader.chains(**cfg)
    midi=check(p)
    tag='source-r071-shift'
    (folder/(tag+'.mid')).write_bytes(midi)
    take=reading(p);take['rounds']=1
    bank['takes'][tag]=dict(config=cfg,take=take)
    report['cases'][tag]=dict(seed=cfg['seed'],sha256=sha256(midi).hexdigest(),contacts=len(take['notes']),
                 seconds=take['length'],events=len(take['bass']),response=p['round024'].get('response71'),instrument=p['instrument'])
    report['memoryPairs'].append(dict(name='shift',ids=[tag],event=10,instrument='harpsichord'))
    if V=='071':
        r=p['round024']['response71']
        assert r['status']=='played'and r['event']==10 and r['source']==json.loads((HERE/'before.json').read_bytes())['cases'][tag]['sha256']
    save(folder/'source.json',bank)
    save(HERE/('before.json'if V=='069'else'takes.json'),report)
if __name__=='__main__':main()
