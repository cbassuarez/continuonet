"""Exploratory uncertainty after the locked test. Resample groups, never attacks."""
from pathlib import Path
import json
import numpy as np
D=Path(__file__).resolve().parent
def evaluate():
    study=json.loads((D/'results.json').read_bytes())
    output={}
    for i,split in enumerate(('test','external')):
        groups=study['groups']['motion'][split]['byGroup']
        rival=study['gates'][split]['history']['rival']
        rng=np.random.default_rng(62314+i)
        pick=rng.integers(len(groups),size=(32768,len(groups)))
        row={}
        for model,baseline in [('adapt',rival),('byte',rival),('adapt','frozen'),('adapt','cold'),('byte','pooled')]:
            diff=np.array([v['losses'][baseline]-v['losses'][model]for k,v in sorted(groups.items())])
            removed=(sum(diff)-diff)/(len(groups)-1)
            boot=diff[pick].mean(1)
            row[model+'-vs-'+baseline]=dict(groups=len(groups),meanGain=float(diff.mean()),
                dropOneRange=[float(removed.min()),float(removed.max())],
                groupResample95=np.quantile(boot,[.025,.975]).tolist(),
                gains=dict(zip(sorted(groups),diff.tolist())))
        output[split]=row
    return output
if __name__=='__main__':
    result=evaluate()
    (D/'sensitivity.json').write_text(json.dumps(result,indent=1)+'\n')
    for part,t in result.items():
        for k,r in t.items():
            print(part,k,*(round(n,6)for n in [r['meanGain'],*r['dropOneRange'],*r['groupResample95']]))
