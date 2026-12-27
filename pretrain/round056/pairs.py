"""Run the fixed-clock contrast without enabling the special dance study."""
import json,sys
from pathlib import Path
from collections import Counter
from itertools import combinations
D=Path(__file__).resolve().parent
ROOT=D.parents[1]
L=ROOT/'local/round056'
sys.path.insert(0,str(D.parent/'round054/behavior'))
import read54 as driver
def read(f):return json.loads(f.read_bytes())
def save(f,x):f.write_text(json.dumps(x,indent=1,default=lambda v:v.item(),allow_nan=False)+'\n')
def replay(arm):
    if arm=='old':
        info=read(D.parent/'round055/receipt.json')['checkpoint']
        p=L.parent/'round055'/info['source']
        pin=info['model']
    else:
        info=read(D/(arm+'.json'))
        p=L/info['source'];pin=info['after_sha256']
    assert driver.fixed33.pins(p,True)['archive']==pin
    panel=driver.panel()
    driver.fixed33.init(p)
    out=[]
    for job in panel:
        w=job['width']
        cfg=job['whole']
        row,_=driver.trial(cfg,w,'whole')
        assert row['status']=='played'
        notes=driver.check42.keys(row['rows'])
        result=dict(arm=arm,meter=cfg['meter'],seed=cfg['seed'],instrument=cfg['instrument'],score=cfg,
                  notes=notes,clock=row['tempo'],judged=row['judge'],bound=row['by_join'],registration=row['registration'])
        if arm=='candidate':
            lead,state=driver.trial(job['lead'],w,'lead')
            assert state and lead['status']=='played'
            for route in ('whole','returning'):
                arr=[driver.trial(dict(job[route],style=name),w,route,state if route=='returning' else None)[0] for name in job['styles']]
                assert all(r['status']=='played' for r in arr)
                result[route]=dict(notes=len(set(driver.fp(driver.check42.keys(r['rows'])) for r in arr))>1,
                    **{k:arr[0][k]!=arr[1][k] for k in ('tempo','registration')},
                    pause=arr[0]['info'].get('pause_ms',0)!=arr[1]['info'].get('pause_ms',0))
        out.append(result)
    save(L/('pairs-'+arm+'.json'),out)
def judge():
    def compare(a,b):
        def hits(x,track):return {(t,m) for t,u,m,h in x['notes'] if h==track}
        def starts(x):return {t for t,u,m,h in x['notes'] if h==2}
        return dict(notes=a['notes']!=b['notes'],rh=len(hits(a,2)^hits(b,2)),attacks=len(starts(a)^starts(b)),
                    bass=len(hits(a,0)^hits(b,0)),clock=a['clock']!=b['clock'],
                    registration=a['registration']!=b['registration'])
    trials={}
    panel=driver.panel()
    for arm in ('old','grid','candidate'):
        rows=read(L/('pairs-'+arm+'.json'))
        assert len(rows)==len(panel)==24 and all(r['score']==q['whole'] for r,q in zip(rows,panel))
        assert all(r['judged']=='accepted' and all(v is True for v in r['bound'].values()) for r in rows)
        trials[arm]={sig:[r for r in rows if r['meter']==sig] for sig in ('3/4','6/8')}
    checks={};first=None
    for arm,sets in trials.items():
        for i,(a,b) in enumerate(zip(*sets.values(),strict=True)):
            assert all(a['score'][k]==b['score'][k] for k in a['score'] if k!='meter')
            item=checks.setdefault(i,dict(seed=a['seed'],instrument=a['instrument']))
            pair=item[arm]=compare(a,b)
            if arm=='candidate' and first is None and a['instrument']=='harpsichord' and pair['attacks']>=2 and not pair['clock'] and not pair['bass']:
                first=i
    for left,right in combinations(trials,2):
        for sig in ('3/4','6/8'):
            for i,(a,b) in enumerate(zip(trials[left][sig],trials[right][sig],strict=True)):
                checks[i][left+'_'+right+'_'+sig]=compare(a,b)
    names=[k for k in checks[0] if k not in ('instrument','seed')]
    summary={k:{metric:sum(bool(item[k][metric]) for item in checks.values()) for metric in checks[0][k]} for k in names}
    assert summary['old']['notes']==2
    styles={sig:{r:sum(any(a[r].values()) for a in group) for r in ('whole','returning')} for sig,group in trials['candidate'].items()}
    print(summary,styles,first)
    save(D/'pairs.json',dict(pin=driver.LOCK,summary=summary,style=styles,selected=first,cases=checks))
if __name__=='__main__':
    if sys.argv[1]=='compare':judge()
    else:replay(sys.argv[1])
