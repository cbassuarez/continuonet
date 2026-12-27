"""Distinguish decisions, landings, audible changes and the effects of quantization."""
from pathlib import Path
import sys,json,gzip
sys.path.insert(0,str(Path(__file__).resolve().parent))
from capture110 import *
def bars(cad):
    return [{k:r[k]for k in ('i','span','kind','bass','pcs')}for r in cad]
def one(panel):
    new=load('110',panel,'byte')
    old=load('107',panel,'old')
    full=load('110',panel,'float')
    if panel=='common':
        norm=json.loads(gzip.decompress((LAB.parent/'round109/107-normal.json.gz').read_bytes()))
        prior=norm['actual']
        assert {k for k,z in new.items()if z['sha']!=prior[k]}==set(old)
        assert all(z['sha']==prior[k]for k,z in old.items())
    else:assert new.keys()==old.keys()
    assert new.keys()==full.keys()==jobs(panel).keys()
    count=Counter();changed=[];precision=[];timing=[]
    attempts=Counter()
    for k,z in new.items():
        f=full[k]
        attempts.update(z['shadow'])
        timing.extend(z['us'])
        count['cases']+=1
        count['divisions']+=z['divisions']
        count['changedWithPrecision']+=int(z['sha']!=f['sha'])
        count['physicalWithPrecision']+=int(z['physical']!=f['physical'])
        if z['sha']!=f['sha']:
            precision.append(dict(case=k,byte=z['sha'],full=f['sha'],cadence=z['cadence']!=f['cadence']))
        count['trials']+=len(z['tests'])
        for t in z['tests']:
            if not t['landed']or 'withdrawn'in t:
                count['rejected']+=1
                continue
            if t['was']==t['now']:continue
            count['adopted']+=1
            count['delivered']+=t['heard']==t['now']
            count['same_notes']+=t['keys']==t['original']
            count['differentPulses']+=int(t['heard']!=t['was'])
        if k not in old or old[k]['sha']==z['sha']:continue
        prev=old[k]
        assert z['meter']==prev['meter']and z['tonus']==prev['tonus']
        assert bars(prev['cadence'])==bars(z['cadence']),(k,bars(prev['cadence']),bars(z['cadence']))
        count['different']+=1
        lower=lambda r:[n for n in r['notes']if n[3]!=2]
        changes={
             'newClock':prev['clock']!=z['clock'],
             'newBass':lower(prev)!=lower(z),
             'newGrips':prev['voices']!=z['voices'],
             'changedCadentialContacts':prev['cadence']!=z['cadence']}
        count.update(changes)
        changed.append(dict(case=k,seed=z['seed'],before=prev['sha'],after=z['sha'],meter=z['meter'],
            original=prev['n'],notes=z['n'],**changes,tests=[t for t in z['tests']if t['was']!=t['now']]))
    return dict(panel=pan.fp(jobs(panel)),observed=pan.fp({k:r['sha']for k,r in new.items()}),
        summary=count,changes=changed,precision=precision,attempts=attempts,
        shadow_us=np.round(np.quantile(timing,[.5,.9,.99]),1).tolist()if timing else [])
def main():
    results={k:one(k)for k in ('common','fresh')}
    for k,w in results.items():
        print(k,w['summary'],w['attempts'])
        for d in w['changes']:print(d['case'],d['meter'],d['changedCadentialContacts'],d['newBass'],[(x['was'],x['now'],x['heard'])for x in d['tests']])
    (HERE/'decisions.json').write_text(json.dumps(results,indent=1)+'\n')
if __name__=='__main__':main()
