"""Verify every switch through the packaged reader, including the no-cue controls."""
from collections import Counter
from pathlib import Path
from hashlib import sha256
import json,sys,os
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
LOCAL=ROOT/'local/round030'
player=Path(sys.argv[1]).resolve()
folder=LOCAL/('takes-'+player.name)
os.chdir(player)
sys.path[:0]=[str(player),str(HERE.parent/'round029'),str(HERE.parent)]
from round024.takes import reading
from clock29 import append,export,verify,test
from r024.ledger24 import canonical,fingerprint
from r030 import measured30
import reader
load=lambda f:json.loads(f.read_bytes())
digest=lambda f:sha256(f.read_bytes()).hexdigest()
def save(f,o):
    f.write_text(json.dumps(o,indent=1,allow_nan=False,default=lambda v:v.item())+'\n')
meta=load(player/'r030/manifest.json')
assert all(digest(player/k)==v for k,v in meta['files'].items())


def job(p):
    return p['round024']['join29']


def actual(p):
    return job(p)['after']['body']['physical']


def issue(cfg,previous):
    after=job(previous)['after'] if previous else None
    p=reader.chains(**dict(cfg,continuation=dict(cfg['continuation'],after=after)))
    reader.verified30(p)
    assert p['seed']==cfg['seed'] and job(p)['before']==(after['digest'] if after else None)
    return p


def finish(cfg):
    tonic=cfg['key'].removesuffix('m')
    return tonic+('2' if tonic[0] in 'GAB' else '3')+'*'+str(3 if cfg['meter']=='3/4' else 4)


def opening(t):
    item=t['item']
    arm=item.get('modes') or [None,item['mode']]
    streams=[]
    for k,mode in enumerate(arm):
        prev=seq=None
        cfgs=[]
        pieces=[]
        for i,seed in enumerate(t['bridge']):
            cfg=dict(item['cfg'],seed=seed,continuation=dict(keep=4))
            if i==0 and mode:
                cfg.update(stroke=dict(event=1,mode=mode))
            p=issue(cfg,prev)
            if i==0:
                assert job(p)['source']==item['sha256'][k]
            seq=append(seq,actual(p),job(p)['pause_ms'])
            assert test(seq)
            cfgs.append(cfg)
            pieces.append(p)
            prev=p
        info=job(prev)['after']['body']
        assert [r['x'] for r in measured30.checked(info)]==t['xs'][k]
        assert fingerprint({k:v for k,v in info.items() if k!='history30'})==t['after']
        streams.append((cfgs,pieces,seq))
    for i,(a,b) in enumerate(zip(streams[0][1],streams[1][1],strict=True)):
        assert a['registration']==b['registration'] and a['structure']==b['structure']
        assert job(a)['pause_ms']==job(b)['pause_ms'] and actual(a)['tempo']==actual(b)['tempo']
        if i:
            assert actual(a)==actual(b) and job(a)['source']==job(b)['source']
        else:
            start,end=(round(z[1]*960) for z in a['bass'][1:3])
            def outside(p):
                return sorted(canonical(r) for r in actual(p)['rows'] if r['track']!=2 or not start<=r['tick']<end)
            assert outside(a)==outside(b)
    return streams


def add(source,report,cfgs,pieces,seq,tag):
    t=dict(rounds=len(pieces),bass=[],notes=[],length=0)
    parts=[]
    for p in pieces:
        cut=job(p)['keep']
        start=t['length']+job(p)['pause_ms']/1000
        v=reading(p)
        duration=v['bass'][cut] if cut else v['length']
        t['bass'].extend(start+x for x in v['bass'][:cut])
        kept=[[m,start+a,start+min(duration,b),r] for m,a,b,r in v['notes'] if not cut or a<duration-.01]
        assert len(kept)==job(p)['notes']
        t['notes'].extend(kept)
        t['length']=start+duration
        parts.append(dict(seed=p['seed'],keep=cut,pause=job(p)['pause_ms'],source=job(p)['source'],
                          hand=job(p)['after']['digest']))
    audit=verify(seq,t['notes'],t['length'])
    midi=export(folder/(tag+'.mid'),p,seq)
    cfg={k:v for k,v in cfgs[-1].items() if k!='continuation'}
    cfg.update(seed=cfgs[0]['seed'],passes=len(pieces))
    source['takes'][tag]=dict(config=cfg,take=t,requests=cfgs)
    report['cases'][tag]=dict(events=len(t['bass']),contacts=len(t['notes']),seconds=t['length'],audit=audit,
        schedule=fingerprint(t),sha256=midi,instrument=cfg['instrument'],seed=cfg['seed'],parts=parts)
    return t


def measure(t,streams,sample,source,report):
    out=dict(key=t['key'],seed=sample['seed'],target=t['lag']+1,draw=sample['winners'])
    item=t['item']
    cfg=item['cfg']
    def arrive(mode):
        last=dict(cfg,finish=finish(cfg),seed=sample['seed'],continuation=dict(keep=None,
                    recall=dict(event=1,lag=t['lag'],mode=mode)))
        return last,[issue(last,stream[1][-1]) for stream in streams]
    last,pair=arrive('full')
    for p,stream in zip(pair,streams,strict=True):
        assert test(append(stream[-1],actual(p),job(p)['pause_ms']))
        assert job(p)['recall']['reference']==sample['midi']
    def same(pair):
        a,b=pair
        return (job(a)['source']==job(b)['source'] and job(a)['pause_ms']==job(b)['pause_ms'] and
                a['registration']==b['registration'] and actual(a)==actual(b))
    if not item['changed']:
        assert same(pair)
        return dict(out,status='same activity')
    checks={}
    for mode in ('cue-muted','prior-muted','recent','timing'):
        _,controls=arrive(mode)
        x,y=map(job,controls)
        assert same(controls) and x['recall'].get('delta')==y['recall'].get('delta')
        checks[mode]=dict(midi=x['source'],status=x['recall']['status'],delta=x['recall'].get('delta'))
    out.update(controls=checks,replay=[job(p)['recall'] for p in pair])
    if any(job(p)['recall']['status']!='offered' for p in pair):
        return dict(out,status='withheld')
    a,b=pair
    assert [job(p)['recall']['delta'] for p in pair]==sample['corrections']
    assert a['registration']==b['registration'] and a['structure']==b['structure']
    assert job(a)['pause_ms']==job(b)['pause_ms'] and actual(a)['tempo']==actual(b)['tempo']
    begin,end=[round(x[1]*960) for x in a['bass'][1:3]]
    def before(p):return sorted(canonical(n) for n in actual(p)['rows'] if n['tick']<begin)
    assert before(a)==before(b)
    def strikes(p):return [n for n in actual(p)['rows'] if n['track']==2 and begin<=n['tick']<end]
    def pitches(p):return {n['pitch'] for n in strikes(p)}
    def interior(p):return {n['pitch'] for n in strikes(p) if n['tick']>begin}
    def finish_keys(p):return [n for n in actual(p)['rows'] if n['tick']>=round(p['bass'][-1][1]*960)]
    def left(p):return [n for n in actual(p)['rows'] if n['track']!=2]
    out.update(upper=[[n['pitch'] for n in strikes(p)] for p in pair],left_equal=left(a)==left(b),
               ending_equal=finish_keys(a)==finish_keys(b))
    if not ((interior(a)-pitches(b))|(interior(b)-pitches(a))):
        return dict(out,status='no distinct note')
    if checks['cue-muted']['status']!='offered':
        return dict(out,status='no matched neutral')
    name='earlier-'+str(t['lag'])+'-'+item['design']+'-'+cfg['instrument']+'-'+str(sample['seed'])
    ids=[name+'-plain',name+'-stroke']
    for i,(p,stream,tag) in enumerate(zip(pair,streams,ids,strict=True)):
        cfgs,pieces,seq=stream
        combined=append(seq,actual(p),job(p)['pause_ms'])
        take=add(source,report,cfgs+[last],pieces+[p],combined,tag)
        if i:
            assert first['bass']==take['bass']
            def prefix(take):
                start,end,now=(take['bass'][k] for k in (1,2,out['target']))
                return sorted(n for n in take['notes'] if n[1]<now and not start<=n[1]<end)
            assert prefix(first)==prefix(take)
        else:first=take
    context=dict(name=name,ids=ids,lag=t['lag'],cue=1,event=out['target'],instrument=cfg['instrument'])
    report['memoryPairs'].append(context)
    return dict(out,status='distinct',**context,cue_s=take['bass'][1],arrival_s=take['bass'][out['target']])


def main():
    source=load(folder/'source.json')
    bank=load(HERE/'takes.json')
    assert source['checkpoint']==bank['checkpoint']==meta['sha256']
    bank['memoryPairs']=[]
    for library in (bank['cases'],source['takes']):
        for k in list(library):
            if k.startswith('earlier-'):del library[k]
    study=dict(checkpoint=meta['sha256'],archive=digest(player.with_suffix('.zip')),panels=[],targets=[])
    for path in sorted(LOCAL.glob('[0-9]-?-*-*.json')):
        t=load(path)
        assert t['source']==digest(HERE/'stream.py') and t['plan']==digest(HERE/'PLAN.md')
        assert t['panel']==digest(HERE/'cues/pairs.json')
        streams=opening(t)
        counts=Counter(s['status'] for s in t['rows'])
        study['panels'].append(dict(key=t['key'],lag=t['lag'],index=t['item']['index'],counts=counts,
                                    n=len(t['rows']),sha256=digest(path),retries=t['failures']))
        for row in t['rows']:
            if row['status']!='switch' and t['item']['changed']:continue
            x=measure(t,streams,row,source,bank)
            print(x['key'],x['seed'],x['status'],x.get('upper'),flush=True)
            study['targets'].append(x)
    assert len(study['panels'])==22 and len(source['takes'])==117+2*len(bank['memoryPairs'])
    study['statuses']=Counter(r['status'] for r in study['targets'])
    save(HERE/'results.json',study)
    save(HERE/'takes.json',bank)
    (folder/'source.json').write_bytes(canonical(source)+b'\n')
    print(study['statuses'])


if __name__=='__main__':main()
