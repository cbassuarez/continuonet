"""Trace placement opportunities without altering the selected performance."""
from pathlib import Path
from collections import Counter,defaultdict
from unittest.mock import patch
import sys,json
D=Path(__file__).resolve().parent
sys.path[:0]=[str(D),str(D.parent/'round095')]
from cross95 import read,cases,path,sha,run
def trace(v):
    source=read(v);spec=run.init(v)
    import reader,priority_runtime
    assert reader.chains is getattr(reader,'round'+v)
    remember=priority_runtime.remember
    def watched(player,detail,decision):
        if detail and detail['applied'] and detail['head']==1:
            offers.append((detail['slot'],float(detail['tilt'][-1]),int(decision[0])))
        return remember(player,detail,decision)
    status=defaultdict(Counter);table={};policies={}
    with patch.object(priority_runtime,'remember',watched):
        for k,c in cases():
            if c['style']!='air' and c['school']!='continuo':continue
            expected=source[k]
            offers=[]
            p=reader.chains(**c)
            assert reader.performance(p)['midi']==expected['midi']
            kinds=Counter()
            for i,(s,row)in enumerate(zip(p['structure'],p['voicelines'],strict=True)):
                kinds['slots']+=1
                if row['action']=='base':
                    kinds['base']+=1
                    keys=expected['segments'][i]['contacts']
                    if len(keys)==3 and all(x[-1]in ('place','spread') for x in keys):
                        kinds['placed']+=1
                if row.get('type'):kinds[row['type']]+=1
                if row.get('type')=='diminution' and row.get('division_verified'):kinds['realDivision']+=1
                kinds['recordedGate']+=any(u['head']==1 and u['applied']for u in row.get('priority05',()))
            assert kinds['recordedGate']<=len(offers),(k,kinds,offers)
            counts=dict(read=1,gateCalls=len(offers),ever=bool(offers),offeredSlots=len(set(i for i,t,d in offers)),
                        nonzero=any(abs(t)>1.e-7 for i,t,d in offers))
            if c['style']=='air':
                for key in ('all',c['meter'],c['school']):
                    status[key].update(kinds);status[key].update(counts)
                if status['all']['read']%24==0:print(k,c['meter'],status['all']['read'],flush=True)
            if c['school']=='continuo':
                policies.setdefault(c['seed'],{})[c['style']]=[(i,round(t,7))for i,t,d in offers]
            table[k]=dict(**counts,slots=kinds['slots'])
    result=Counter()
    for t in policies.values():
        assert len(t)==4
        for style in ('chaconne','passacaille','sicilienne'):
            result[style]+=int(t[style]!=t['air'])
    assert status['all']['gateCalls']>=status['all']['recordedGate']>0
    return dict(source=sha(Path(__file__)),input=sha(path(v)),archive=spec['after_sha256'],
                summary=status,observedPolicies=len(policies),different=result,changed=policies[951013])
if __name__=='__main__':
    v=sys.argv[1]
    x=trace(v)
    (D/('trace'+v+'.json')).write_text(json.dumps(x,indent=1)+'\n')
    print(x['summary']['all'],x['different'])
