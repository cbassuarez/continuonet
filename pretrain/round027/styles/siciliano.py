"""Post-panel transfer only, using the frozen R025 title and pulse tables."""
import json
import sys
from pathlib import Path
from hashlib import sha256
from itertools import combinations
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from catalog import OUT,bank
import collect,fit

FAMILIES={'3-9':('4593716','4546321'),'2v-5':('4671244','4688064','4908161')}
LICENSE='https://creativecommons.org/publicdomain/mark/1.0/'


def main():
    assert __debug__
    fit.read()
    candidates=json.loads((OUT/'candidates.json').read_bytes())
    ids={k for v in FAMILIES.values() for k in v}
    rows={k:candidates[k] for k in ids}
    credits={}
    assert not set(rows)&set(fit.BANK)
    assert ids<=set(fit.INFO['excluded'])
    for k,payload in bank.members(bank.SRC/'metadata.tar.gz',{a['metadata'].lstrip('./'):k for k,a in rows.items()}):
        meta=json.loads(payload)
        q=rows[k]
        assert '[ID '+next(label for label,v in FAMILIES.items() if k in v) in q['title']
        assert 'Bezeichnung standardisiert: Siciliano' in q['subtitle']
        assert q['license']=='publicdomain' and q['license_url']==LICENSE==meta['data']['license_url']
        assert str(meta['score']['id'])==k and not meta['data'].get('opened_dispute')
        assert '1767' in q['composer_name'] or '1775' in q['composer_name']
        credits[k]=dict(mxl=q['mxl'],title=q['title'],license=LICENSE,standardized='Siciliano',
            url='https://musescore.com/user/'+str(meta['score']['user']['id'])+'/scores/'+k)
    allmxl={k:d['mxl'] for k,d in fit.INFO['credits'].items() if k in fit.TRAIN}
    allmxl.update({k:a['mxl'] for k,a in rows.items()})
    shapes={}
    samples={}
    for k,raw in bank.members(bank.MXL,{v.lstrip('./'):k for k,v in allmxl.items()}):
        sig=sha256(raw).hexdigest()
        if k in fit.TRAIN:
            assert sig==fit.INFO['credits'][k]['sha256']
        else:
            credits[k]['sha256']=sig
        info,cube,grams=collect.fold(k,collect.mxl(k,raw))
        shapes[k]=(info['shape'],grams)
        if k in rows:
            samples[k]=dict(source=info,cube=cube)
    matches=[]
    for a,b in combinations(sorted(shapes),2):
        if not ({a,b}&ids):
            continue
        n=len(shapes[a][1]&shapes[b][1])
        if shapes[a][0]==shapes[b][0] or n:
            matches.append([a,b,n])
            assert not ({a,b}&set(fit.TRAIN))
    report={}
    for family,keys in FAMILIES.items():
        for k in keys:
            sample=samples[k]
            fit.GROUP[k]=('anonymous',family,'S','line','de')
            fit.BANK[k]=sample['cube']
            metrics={}
            for task in ('dotted','renew'):
                estimator=fit.Estimate(task,'all',fit.TRAIN)
                for sig in ('6/8','12/8'):
                    if sig not in sample['source']['meters']:
                        continue
                    obs=estimator.targets[k]
                    counted=[v for (m,p),v in obs.items() if m==sig and p!='-']
                    support,scores=estimator.assess(k,paired=sig)
                    metrics[task+'/'+sig]=dict(counts=fit.columns(counted) if counted else [0,0],
                                               support=support,scores=scores)
            report[k]=dict(family=family,primary=k==keys[0],metrics=metrics,**sample['source'])
    bank.write(HERE/'siciliano.json',dict(credits=credits,report=report,matched=matches,
                prior_counts=fit.INFO['compressed_sha256'],plan=sha256((HERE/'SICILIANO.md').read_bytes()).hexdigest()))
    for k,row in report.items():
        print(k,row['meters'],[(label,data['counts'],data['support']['n']) for label,data in row['metrics'].items()])


if __name__=='__main__':
    main()
