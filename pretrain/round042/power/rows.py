"""Observe only committed single-figure intervals. No model fitting or player changes."""
from collections import Counter,defaultdict
from math import fsum,exp
from pathlib import Path
from hashlib import sha256
import sys,json,os
for k in ('VECLIB_MAXIMUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):
    os.environ[k]='1'
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
OUT=ROOT/'local/round042/power'
PLAYER=ROOT/'local/round041/player-724c04d7e33e'
PINS={
    'local/round041/player-724c04d7e33e.zip':'363939e17388e1240a1f0259dd7a4b97d9613a18022becb326f0eeeb5b0f1dd3',
    'local/round041/player-724c04d7e33e/r041/manifest.json':'6308fa3711053059b4b5de27b2a523ce5662c9246fe5188af991c481cc1573a6',
    'local/round041/player-724c04d7e33e/r027/state.bin':'99cb8e752b55fc350919b3db5e52866789084e945d3aac3bb72354ef05018159',
    'pretrain/round026/sequence/stream26.py':'3039a43cc1e2b811d46e6ae5615d280604bec5b0484c70587d1ac025915983ae',
    'pretrain/round026/sequence/results.json':'b65367986f29e340028379f17cb15a18a79634acce7c7f15952601b45804610c',
    'pretrain/round026/pace/pace.py':'5f1724ff73496b757fb0978c7a301f181fbd7fcca22b892baf5481f6922b6d7f',
    'pretrain/round025/returns/measurements.json':'4f4598d17b13e925a3e5ba002703e89701075a30097f38d7d733072f4a0c0b7a',
    'pretrain/round027/precision/readback.json':'54d4fd1c4a06fa6ae83b340ff7a845da0ab69b0455e64c525d31afc87fa00bc0',
    'pretrain/round030/power/acord.json':'feb797d25a07531c0f284c5e44948bb78cf33fc5b6b4fdf389a3367801b14816',
    'local/rhythm/micro-05/performance/cells.jsonl':'f1c8b110225027a091f315f7f8b1d6b69f0de8f2bb3b4a79abab0c502368da03',
    'local/round025/returns/rows.json':'05c14b89b00c2318549f12dc9838749bfcb9717d605b7015b9e4e849893bb971'}
LAGS=(8,16)


def sha(raw):
    return sha256(raw).hexdigest()


def read(path):
    raw=(ROOT/path).read_bytes()
    if path in PINS:assert sha(raw)==PINS[path],path
    return json.loads(raw)


def install():
    for path,pin in PINS.items():
        assert sha((ROOT/path).read_bytes())==pin,path
    seal=read('local/round041/player-724c04d7e33e/r041/manifest.json')
    for path,pin in seal['files'].items():
        assert sha((PLAYER/path).read_bytes())==pin,path
    sys.path.insert(0,str(PLAYER))
    from r027 import memory27 as net
    sys.path.insert(0,str(ROOT/'pretrain/round026/sequence'))
    import stream26
    assert Path(net.__file__).parent==PLAYER/'r027'
    return net,stream26


def estimate(z):
    return 1/(1+exp(-z))


def pathflags(path):
    a,b=path[0],path[-1]
    equal=lambda parts:all(a[k]==b[k] for k in parts)
    bass=a['bass']==b['bass']
    phase=equal(('meter','written','downbeat','pulse')) and b['written'] in (.5,1.,2.)
    return dict(manual=all(d['source']!='auto' for d in path),
                exact=equal(('meter','written','quarter_offset','bass','figures')),
                bass=bass,metric=phase,near=bool(phase and (a['bass']-b['bass'])%12==0),
                supported=b['written'] in (.5,1.,2.))


def score():
    net,stream=install()
    history,targets=stream.streams()
    assert len(targets)==8586 and len(history)==175
    fit=[r for r in targets if r['split']=='train']
    assert len(fit)==5712 and {r['work'] for r in fit}=={1,2,3}
    mean=fsum(float(w)*r['y'] for w,r in zip(stream.old.weights(fit),fit,strict=True))
    assert 0<mean<1
    reference=read('pretrain/round026/sequence/results.json')['summary']
    score_only=read(PLAYER/'r025/returns/returns25.json')['score']
    assert len(score_only)==4
    with (ROOT/'local/rhythm/micro-05/performance/cells.jsonl').open() as f:
        cells={(v['work'],v['player'],v['take'],v['position']):v for v in map(json.loads,f)}
    pairs=read('local/round025/returns/rows.json')['performed']
    matches={(int(r['work']),r['player'],r['take'],r['event']):r['lag'] for part in pairs.values() for r in part}
    result=[]
    for row in targets:
        tag,i,w=row['tag'],row['i'],row['work']
        if w<=3:continue
        assert row['split']=={4:'dev',5:'test'}[w]
        h=history[tag]
        k=i
        while k>0 and k-1 in h:k-=1
        xs=[h[j] for j in range(k,i)]
        assert len(xs)>=4 and row['y']==h[i][0]+.5
        assert row['recent']==[x[0]+.5 for x in xs[-4:]]
        match=matches.get((*tag,i))
        assert bool(match)==row['matched']
        def baseline(label):
            coeff=reference[label]
            return fsum(v*x for v,x in zip(coeff,row['x'][:len(coeff)],strict=True))
        b=baseline('summary')
        def use(seq,mode='full',lag=8):
            return estimate(b+net.score(seq,lag,mode))
        full=use(xs)
        assert full==use(xs,'full',16) and net.score([],8,'full')==0
        if k and (len(result)%61==0):
            assert use([h.get(j) for j in range(i)])==full
        reversed_activity=[[y[0],*x[1:]] for x,y in zip(xs[:-4],reversed(xs[:-4]),strict=True)]+xs[-4:]
        prob=dict(full=full,summary=estimate(b),recent4=use(xs,'recent'),no_activity=use(xs,'timing'),
                  older_muted=use(xs,'prior-muted'),reverse=use(reversed_activity),
                  recent_fit=estimate(baseline('recent')),prevalence=mean,
                  written25=estimate(fsum(v*x for v,x in zip(score_only,row['x'][:4],strict=True))),
                  cap8=use(xs[-8:]),cap16=use(xs[-16:]))
        assert len(xs)>16 or prob['cap16']==full
        info=dict(work=w,player=tag[1],take=tag[2],i=i,y=row['y'],matched=match,
                  length=len(xs),prob=prob,lags={})
        distances=(*LAGS,match) if match is not None and match not in LAGS else LAGS
        for d in distances:
            if len(xs)<d:
                assert use(xs,'cue-muted',d)==full
                continue
            path=[cells[*tag,j] for j in range(i-d,i+1)]
            if any(a['anchors'][1]!=z['anchors'][0] for a,z in zip(path,path[1:])):continue
            bit=int(xs[-d][0]+.5)
            flip=xs.copy()
            flip[-d]=[-xs[-d][0],*xs[-d][1:]]
            mute=use(xs,'cue-muted',d)
            assert use(flip,'cue-muted',d)==mute
            short=use(xs[-16:],'cue-muted',d) if d<=16 else None
            info['lags'][d]=dict(**pathflags(path),flag=bit,cue_muted=mute,flipped=use(flip),cap16_muted=short)
        result.append(info)
        if len(result)%750==0:print(len(result),flush=True)
    assert Counter(v['work'] for v in result)=={4:957,5:1917}
    return result


if __name__=='__main__':
    assert __debug__ and sys.dont_write_bytecode
    rows=score()
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'rows.json').write_text(json.dumps(dict(method=sha(Path(__file__).read_bytes()),rows=rows),
        sort_keys=True,separators=(',',':'),allow_nan=False)+'\n')
    print('verified',len(rows))
