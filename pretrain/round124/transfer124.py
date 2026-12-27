"""Recheck the frozen byte reader with the later panels and counterfactual histories."""
from pathlib import Path
import sys,time
DIR=Path(__file__).resolve().parent
sys.path.insert(0,str(DIR))
from fit124 import *
def measure_time(p,x):
    reps=[]
    for _ in range(5):
        h=np.zeros(len(p['V']),'f')
        t=time.perf_counter()
        for row in x[:512]:
            y,h=law.one(row,h,p)
            law.probabilities(y)
        reps.append((time.perf_counter()-t)*1.e6/512)
    return dict(bytes=sum(w.nbytes for w in p.values()),microseconds=round(float(np.median(reps)),3))
def assess_all():
    z=load(D/'choice.json')
    assert z['pins']==pins() and z['choice']=='original'
    assert not any(row['eligible']for row in z['candidates'].values())
    raw,_=corpus()
    model=unpack(load(BASE))
    fp=choice()[1]
    data=panels(raw,reserve=True)
    shuffle=panels(raw,'shuffle',True)
    for ms in (35,90):
        tag=f'test{ms}'
        data[tag]=Examples(streams(raw,[5],spread=ms))
        shuffle[tag]=Examples(streams(raw,[5],spread=ms),control='shuffle')
    ref=baseline(merge(raw))
    result=dict(choice=digest(D/'choice.json'),sizes={},heads={},safety={},storage=dict(
        encoded=BASE.stat().st_size,byte=measure_time(model,data['work'].x),fp=measure_time(fp,data['work'].x)))
    reports=result['scores']={}
    def add(k,d,other,model,fp,ref):
        result['sizes'][k]=totals(d)
        tests=dict(original=predict(model,d),float=predict(fp,d),marginal=np.broadcast_to(ref,d.y.shape),
                   reset=predict(model,d,'zero'),shuffle=predict(model,other))
        reports[k]={tag:metrics(d,p,True)for tag,p in tests.items()}
        use=select(d.x)
        result['safety'][k]=dict(n=int(use.sum()),changed=int((tests['original'][use,:11].argmax(1)!=
              tests['float'][use,:11].argmax(1)).sum()),inconsistent=int((tests['original'][use,12]>
              tests['original'][use,2:11].sum(axis=1)).sum()))
        if k in z['scores']['original']:
            for label in ('all','ordinary'):assert reports[k]['original'][label]==z['scores']['original'][k][label]
    for k,d in data.items():add(k,d,shuffle[k],model,fp,ref)
    for k,training,base,d in folds(raw):
        add(k,d,Examples(streams(raw,[int(k[-1])]),control='shuffle'),unpack(store(base,8)),base,baseline(training))
    for head in TASKS:
        tests={}
        for label,panel in [('devScores',('work','composer')),('devPerformance',('held2','held3')),
                            ('transferScores',('earlier',)),('transferPerformance',('test',))]:
            def enough(k):
                s=result['sizes'][k]['support']['all']['active']
                return s[0]>=20 and s[1]>=3
            if not all(enough(k)for k in panel):
                tests[label]=dict(enough=False)
                continue
            losses={mode:round(float(np.mean([reports[k][mode]['all'][head]['loss']for k in panel])),7)
                    for mode in ('original','marginal','reset','shuffle')}
            tests[label]=dict(enough=True,loss=losses,better=losses['original']<losses['marginal'])
        result['heads'][head]=dict(test=tests,use=all(x.get('better',False)for x in tests.values()))
    return result
if __name__=='__main__':
    a=assess_all()
    for k,v in a['heads'].items():print(k,v['use'],v['test']['transferScores'],v['test']['transferPerformance'])
    save(D/'transfer.json',a)
