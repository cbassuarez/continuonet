"""Read the sealed tables back through the public call and compare selected legal routes."""
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
import json,sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import collect,fit,rank38,controls38

def choose(order):
    return next((r for r in order if r['y']==1),None)

def main():
    assert __debug__
    result=json.loads((HERE/'results.json').read_bytes())
    assert all(collect.sha(HERE/k)==v for k,v in result['pins'].items())
    path=collect.LOCAL/'labels.jsonl'
    assert collect.sha(path)==result['labels']
    batch=list(map(json.loads,path.read_bytes().splitlines()))
    comparisons={}
    examples=[]
    for split in ('train','calibration','test'):
        rows=fit.label_rows(batch,split)
        sites=fit.grouped(rows,'site')
        stats=Counter(sites=len(sites),requests=len({r['request'] for r in rows}),
            reachable_requests=len({r['request'] for r in rows if r['y']}))
        for (j,slot),values in sites.items():
            item=batch[j]
            s,=[v for v in item['slots'] if v['i']==slot]
            # Only the hand assignments and local geometry survive this call.
            p={'fingering':{'assignments':item['assignments']}}
            g=SimpleNamespace(t=s['grip']['t'],z=s['grip']['z'])
            for v,u in zip(values,s['routes'],strict=True):
                args=(p,g,*v['route'],u['proposal'])
                v['runtime']=controls38.predict(*args)
                assert rank38.predict(*args)==rank38.score(v['x'])==v['runtime']['byte']
                assert rank38.predict(*args,quantized=False)==rank38.score(v['x'],False)==v['runtime']['float']
                stats['runtime_checks']+=1
            orders={k:sorted(values,key=lambda v:-v['runtime'][k]) for k in ('byte','float','free')}
            orders['original']=values
            a=orders['byte']
            pick=choose(a)
            stats['natural_candidates']+=not s['reserved']
            stats['natural_success']+=bool(pick and not s['reserved'])
            if not pick:continue
            stats['selected']+=1
            role,direction=pick['route']
            stats['third' if role==3 else 'fifth']+=1
            stats['up' if direction==1 else 'down']+=1
            for k,other in orders.items():
                before=choose(other)
                assert before is not None
                if before['route']!=pick['route']:
                    stats[k+'_changed']+=1
                    stats[k+'_voice_change']+=before['route'][0]!=role
            if split=='test' and a[0]['y']!=orders['free'][0]['y']:
                examples.append(dict(cfg=item['cfg'],slot=slot,
                  routes=[dict(route=r['route'],available=r['x']['available'],label=r['y'],
                               prediction=r['runtime']['byte']) for r in values]))
        comparisons[split]=stats
    out=dict(script=collect.sha(Path(__file__)),source=collect.sha(HERE/'results.json'),
             held_differences=examples,comparisons=comparisons)
    (HERE/'audit.json').write_text(json.dumps(out,indent=1,sort_keys=True)+'\n')
    print(comparisons)

if __name__=='__main__':main()
