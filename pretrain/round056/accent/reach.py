"""Observe which pulse labels were offered in the division chooser. Forgo ambiguous retries."""
from collections import Counter
from pathlib import Path
import sys,json
from unittest.mock import patch
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent))
from pairs import driver,read,save,L
def run(arm):
    info=read(D.parent/(arm+'.json'))
    p=L/info['source']
    assert driver.fixed33.pins(p,True)['archive']==info['after_sha256']
    driver.fixed33.init(p)
    import voice15,reader,substitution15,keyaudit,meter12
    original=voice15.Player.choose12
    def hook(self,i,j,base,X):
        k=original(self,i,j,base,X)
        if j==1:
            frame=sys._getframe(1)
            assert frame.f_code.co_name=='arrange'
            where=frame.f_locals
            c=where['cands'];t=where['beat']
            assert len(c)==len(X)
            attempts.setdefault(i,set()).add((
                tuple(self.log[-1]['rhythm_forecast']),t,self.listener.unit,len(c),
                tuple(sorted({item['beat'][0] for item in c})),tuple(c[k]['beat'])))
        return k
    cases=[]
    for ref in read(L/('pairs-'+arm+'.json')):
        if ref['meter']!='6/8':continue
        cfg=ref['score'];attempts={}
        with patch.object(voice15.Player,'choose12',hook),driver.fixed33.fixed(len(ref['clock'])):
            piece=reader.chains(**cfg)
        raw=reader.verified56(piece)
        notes,clock,ppq=dec=keyaudit.decode(raw)
        assert [list(n) for n in notes]==ref['notes'] and [list(t) for t in clock]==ref['clock']
        assert substitution15.verify(*dec,piece['fingering']['assignments'])
        ticks=[t for t,u,m,h in notes if h==2]
        counts=Counter()
        rows=[]
        for i,(r,s) in enumerate(zip(piece['voicelines'],piece['structure'],strict=True)):
            counts['slots']+=1
            if 'rhythm_forecast' not in r:continue
            counts['forecast']+=1
            top=meter12.NAMES[max(range(10),key=r['rhythm_forecast'].__getitem__)]
            counts['top_'+top]+=1
            if 'model_beat' not in r:continue
            counts['divided']+=1
            match=[a for a in attempts.get(i,()) if list(a[0])==r['rhythm_forecast'] and list(a[-1])==r['model_beat']]
            if len(match)!=1:
                counts['untraced']+=1
                continue
            _,t,unit,n,choices,winner=match[0]
            assert unit==1440
            if t+unit>round(960*(s['t']+s['d'])):
                counts['partial']+=1
                continue
            actual=meter12.NAMES[meter12.classify(meter12.positions(ticks,t,unit))]
            counts['complete']+=1
            counts['different_classes']+=len(choices)>1
            counts['offered']+=top in choices
            counts['selected']+=top==winner[0]
            counts['heard']+=top==actual
            counts['matches_choice']+=winner[0]==actual
            if top=='triple':
                counts['triple']+=1
                counts['triple_offered']+=top in choices
                counts['triple_selected']+=top==winner[0]
                counts['triple_heard']+=top==actual
            rows.append(dict(slot=i,t=t,likely=top,categories=choices,proposed=winner[0],heard=actual,count=n))
        cases.append(dict(seed=cfg['seed'],instrument=cfg['instrument'],counts=counts,rows=rows))
    counts=sum((v['counts'] for v in cases),Counter())
    print(arm,counts)
    save(D/('reach-'+arm+'.json'),dict(checkpoint=info['checkpoint'],totals=counts,cases=cases))
if __name__=='__main__':run(sys.argv[1])
