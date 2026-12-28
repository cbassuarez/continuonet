"""A control and an optional contact movement on the same practice reader."""
from collections import Counter
import json
from pathlib import Path
import sys
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import passage_audit as audit
import preview

DEST=audit.LOCAL/'middle'

def exercises():
    for seed in range(73500,73512):
        for meter,unit in [(4,4),('6/8',3)]:
            text=' | '.join(f'{b}*{n*unit}' for b,n in [
                ('F3',2),('D3:6',1),('G2',2),('C3',1),('A2',2),('D3:6',1),('G2:7',1),('C3',1)])
            yield dict(text=text,key='C',meter=meter,passes=1,seed=seed,tries=4,silent=[],
                       instrument='harpsichord',bpm=58,timing='micro',closing='key',
                       style='air',school='diruta',florid=1)


def pair(api,c):
    reader=api['reader']
    opt=api['placement']
    assert reader.chains._placement
    logs=[]
    def watch(base,trial,move,credit,status):
        logs.append(dict(move=move,credit=credit,status=status))
    with patch.object(reader,'chains',reader.chains.__wrapped__):
        old=audit.capture(api,c)
    with patch.object(opt,'observed',watch):
        new=audit.capture(api,c)
    assert old['played']==new['played'] and old['score']==new['score'] and old['bass']==new['bass']
    assert old['verified']==new['verified']
    changed=old['sha256']!=new['sha256']
    if changed:
        assert logs[-1]['status']=='issued'
        _,_,tick,newtick,key,gap,*_=logs[-1]['move']
        a=sorted(old['contacts'],key=lambda x:(x['tick'],x['m']))
        b=sorted(new['contacts'],key=lambda x:(x['tick'],x['m']))
        delta=[(x,y) for x,y in zip(a,b,strict=True) if x!=y]
        assert len(delta)==2, delta
        (x,y),(u,v)=delta
        assert x['hand']==y['hand']==u['hand']==v['hand']=='R'
        assert x['m']==y['m']==u['m']==v['m']==key
        assert x['end']==tick-gap and y['end']==newtick-gap
        assert x['on']==y['on'] and u['off']==v['off']
        assert u['tick']==tick and v['tick']==newtick
        logs[-1]['seconds']=[u['on'],v['on']]
    else:
        assert old==new
    if not c['florid']:assert not changed
    return dict(cfg=c,status='issued' if changed else (logs[-1]['status'] if logs else 'bypass'),
                changed=changed,logs=logs,old=old,new=new)


def main():
    assert preview.PLACEMENT and __debug__
    api,meta=audit.load(None)
    out=DEST/meta['session'][:12]
    out.mkdir(exist_ok=True,parents=True)
    print(out,meta,flush=True)
    results=[]
    for amount in (1,0):
        for config in exercises():
            c=dict(config,florid=amount)
            try: row=pair(api,c)
            except ValueError as ex:row=dict(cfg=c,status='unavailable',error=str(ex))
            print(c['seed'],c['meter'],amount,row['status'],row.get('logs',[])[-1:] if row.get('changed')
                  else row.get('error',''),flush=True)
            results.append(row)
            (out/'panel.json').write_text(json.dumps(dict(**meta,results=results),allow_nan=False)+'\n')
    print(Counter(r['status'] for r in results))

if __name__=='__main__':main()
