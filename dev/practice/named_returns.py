"""Exercise the optional named attack history with the shared native reader."""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import portable_check as port
import portable_stream as stream


def save(path,obj):
    data=json.dumps(obj,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()+b'\n'
    if path.exists():
        assert path.read_bytes()==data,path
    else:
        path.write_bytes(data)
    return sha256(data).hexdigest()


def trial(api,c,save_to=None):
    labels=c['form']['order']*c['passes']
    history={}
    issued=[]
    native=api['reader'].chains
    def observe(**kwargs):
        incoming=deepcopy(kwargs)
        result=native(**kwargs)
        join=result['round024']['join29']
        after=join['after']
        body=after['body']
        i=len(issued)
        current=labels[i]
        prior=incoming['continuation']['after']
        if prior:
            b=prior['body']
            assert prior['digest']==api['fingerprint'](b)==join['before']
            state=b['strains']
            assert state['focus']==current
            assert state['recall']==history
            assert set(state['heard'])==set(history)
            if current in history:
                assert b['form106']['past']==state['heard'][current]['past']
            else:
                assert 'form106' not in b
            if issued:
                for k in ('starts','physical','last','owed'):
                    assert b[k]==issued[-1]['body'][k]
        start=body['starts'][-1]
        limit=body['physical']['cut']
        keys=[]
        for r in body['physical']['rows']:
            if r['tick']>=start and r['track']==2:
                assert r['tick']<limit
                keys.append([r['tick']-start,r['pitch']])
        assert len(keys)==len(set(map(tuple,keys)))
        history[current]=dict(ticks=limit-start,keys=sorted(keys))
        if save_to and i in (2,4):
            assert incoming.pop('projection') is None
            path=save_to/('A2.json' if i==2 else 'A3.json')
            print(path,save(path,incoming),flush=True)
        issued.append(dict(body=body,keys=len(keys),label=current,seed=incoming['seed']))
        return result
    with patch.object(api['reader'],'chains',observe):
        r=json.loads(api['realize'](json.dumps(c)))
    assert 'error' not in r,r.get('error')
    assert labels==[x['label'] for x in issued]
    assert [x['seed'] for x in issued]==[s['seed'] for s in r['trace']['sections']]
    return dict(sha=r['sha256'],counts=[x['keys'] for x in issued],seeds=[x['seed'] for x in issued])


def main(number,full):
    player,files,raw,meta=port.build(number,recall=True)
    out=port.OUT/'named'/meta['session'][:12]
    out.mkdir(parents=True,exist_ok=True)
    sys.path.insert(0,str(player))
    os.chdir(player)
    api={}
    exec(compile(raw['bridge.py'],'bridge.py','exec'),api)
    assert Path(api['reader'].__file__).parent==player
    rows=[]
    for k in ('harpsichord','organ'):
        for seed in (71107,71102):
            cfgs=stream.requests(raw,k,seed)
            for name in sorted(cfgs,key=lambda n:n!='Rondeau'):
                c=cfgs[name]
                target=out if name=='Rondeau' and k=='harpsichord' and seed==71107 else None
                result=trial(api,c,target)
                print(name,k,seed,result['counts'],flush=True)
                rows.append(dict(name=name,instrument=k,seed=seed,**result))
                if not full:return
    save(out/'named.json',dict(meta=meta,rows=rows))


if __name__=='__main__':
    main(sys.argv[1] if len(sys.argv)>1 else '165','--full' in sys.argv)
