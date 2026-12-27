"""Additional, deliberately open positions before the semitone."""
from pathlib import Path
from itertools import product
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import probe as study

def main():
    study.start()
    import reader
    from r022.cadence import policy
    rows=[]
    for head,family,degree in product(('F3 Eb3','D3 F3'),('6','763'),('V','v')):
        name=head+' '+family+' '+degree
        quality='85n3' if degree=='V' else '853'
        study.TESTS[name]=('Cm',4,70,'C3*2 '+head+' | Ab2:'+family+'*2 G2:'+quality+'*2',[3])
        for seed in study.SEEDS:
            cfg=study.config(name,seed)
            result=study.assay(name,cfg)
            for hit in result.get('sites',()):
                if not hit['details']:
                    continue
                p=reader.chains(**cfg,pince=dict(event=hit['event']))
                base=reader.chains(**cfg)
                arrived,=[a for a in p['round024']['details']['approaches'] if a['event']==4]
                assert arrived['degree']==degree
                assert arrived['family']==('sixth' if family=='6' else 'retained-seventh')
                assert policy.inspect(base)==policy.inspect(p)==[arrived]
                selected,=p['round024']['pince']['decisions']
                hit['details']['keys']=[n[2] for n in selected['notes']]
                hit['details']['faults']=arrived['faults']
                hit['details']['clean']=not arrived['faults'] and hit['details']['judge']=='passed'
            rows.append(dict(result,seed=seed,head=head,family=family,degree=degree))
    winners=[dict(head=r['head'],family=r['family'],degree=r['degree'],seed=r['seed'],**h['details'])
             for r in rows for h in r.get('sites',()) if h['details']]
    report=dict(all=study.summary(rows),winners=winners,
           groups={f+d:study.summary([r for r in rows if r['family']==f and r['degree']==d])
                   for f,d in product(('6','763'),('V','v'))})
    (study.HERE/'flank.json').write_text(json.dumps(report,indent=1,allow_nan=False,default=lambda v:v.item())+'\n')
    print(report['all'])
    print([(v['head'],v['family'],v['degree'],v['seed'],v['event'],v['clean']) for v in winners])


if __name__=='__main__':
    main()
