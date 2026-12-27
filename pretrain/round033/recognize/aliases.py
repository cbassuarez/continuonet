"""Post-panel spelling check on a contrast, deliberately separate from recognition."""
import argparse
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from run import DATA,OUT,BASE,init,pins,read,digest,encode

ADDITIONAL={'3/4':dict(ciacona='chaconne',chacone='chaconne',passacalio='passacaille'),
            '6/8':dict(siciliano='sicilienne',giga='gigue',jig='gigue')}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('player',type=Path,nargs='?',default=BASE)
    ap.add_argument('--dance',action='store_true')
    args=ap.parse_args()
    player=args.player.resolve()
    info=pins(player,args.dance)
    name=info['checkpoint'][:12]+('-dance' if args.dance else '')
    path=OUT/(name+'.jsonl')
    summary=json.loads((HERE/(name+'.json')).read_bytes())
    assert summary['pins']['observations']==digest(path.read_bytes())
    header,*rows=map(json.loads,path.read_bytes().splitlines())
    assert info==header
    init(player)
    results=[]
    seen=set()
    for r in rows:
        q=r['common']
        meter=q['meter']
        group=(r['clock'],meter,q['instrument'])
        if group in seen:continue
        names={**DATA['aliases'][meter],**ADDITIONAL[meter]}
        both=sorted(set(names.values()))
        originals=[r['rows'][s] for s in both]
        if 'declined' in originals[0] or 'declined' in originals[1]:continue
        if originals[0]['notes']==originals[1]['notes']:continue
        seen.add(group)
        readings={}
        for s in [*both,'unspecified',*names]:
            config=dict(q,style=s)
            assert digest(encode({k:v for k,v in config.items() if k!='style'}))==r['input']
            v=read(config,r['clock'])
            if s in both:assert encode(v)==encode(r['rows'][s])
            readings[s]=v
        checks={}
        for s,c in names.items():
            target=readings[c]['midi']
            generic=readings['unspecified'].get('midi')
            h=readings[s].get('midi')
            checks[s]=dict(canonical=c,matches=h==target,
                           matches_generic=h is not None and h==generic,
                           informative=generic is not None and target!=generic)
        results.append(dict(clock=r['clock'],common=q,input=r['input'],checks=checks,
            midi={s:v.get('midi') for s,v in readings.items()},
            failures={s:v['declined'] for s,v in readings.items() if 'declined' in v}))
    target=HERE/(name+'-aliases.json')
    report=dict(checkpoint=info['checkpoint'],posthoc=True,observations=digest(path.read_bytes()),
                script=digest(Path(__file__).read_bytes()),active=results)
    target.write_text(json.dumps(report,indent=1,sort_keys=True)+'\n')
    print(target,len(results),'informative strata')
    for r in results:
        print(r['clock'],r['common']['meter'],r['common']['instrument'],r['common']['key'],
            {name:test['matches'] for name,test in r['checks'].items() if test['informative']})
    assert all(v['matches'] for r in results for k,v in r['checks'].items() if k.isupper() or args.dance)

if __name__=='__main__':
    main()
