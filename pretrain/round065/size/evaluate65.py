"""Hold out pieces and performers. Score the installed representation from disk as well."""
from pathlib import Path
import sys,json
import numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from fit65 import data,Rows,dump,pin,sha,law,levels
state=json.loads(pin(D/'trained.json','1d7398b05bb501cf4ad68014526397539f720042d0186ddeccdf625bd285a53c').read_bytes())
for k,h in state['pins'].items():assert sha(D/k)==h

def probability(d,type_,depth,byte=False,leave=False,flip=False):
    X=d.X(depth,flip)
    out=np.zeros((len(d.y),3))
    for pid in set(d.player)if leave else ('all',):
        sel=(d.player==pid) if leave else d.all
        model=(state['pretrain']if type_=='pretrain'else state['transfer'][pid][type_])[depth]
        vec=model['raw']
        if byte:
            vec={k:np.array(model['byte'][k]['codes'])*model['byte'][k]['scale'] for k in vec}
        a,b=[1/(1+np.exp(-X[sel]@vec[k]))for k in ('join','triple')]
        out[sel]=np.column_stack((1-a,a*(1-b),a*b))
        if byte and not flip:
            for i in np.flatnonzero(sel)[::max(1,int(sel.sum())//7)]:
                np.testing.assert_allclose(out[i],law.forecast(d.x[i],d.entry[i],model['byte']),rtol=1.e-12)
    np.testing.assert_allclose(out.sum(1),1.)
    return out

def comparison(d,written=False):
    masks=dict(all=d.all,entry=d.entry,inside=~d.entry,rapid=d.fast,
               fastEntry=d.entry&d.fast,fastInside=~d.entry&d.fast,eight=np.array([len(z)==8 for z in d.x]))
    weights={k:d.weight(sel)for k,sel in masks.items()}
    triples={k:d.weight(sel&(d.y>1))for k,sel in masks.items()}
    per={k:d.weight(d.group==k)for k in np.unique(d.group)}
    ys=np.eye(3)[d.y-1]
    def stats(p):
        ce=-np.log(p[np.arange(len(p)),d.y-1])
        bs=((p-ys)**2).sum(1)
        cl=(p.argmax(1)==d.y-1).astype(float)
        jo=-np.log(np.where(d.y==1,p[:,0],1-p[:,0]))
        tr=-np.log(np.where(d.y==2,p[:,1],p[:,2])/(p[:,1]+p[:,2]))
        res={}
        for label,w in weights.items():
            v=triples[label]
            res[label]=dict(loss=w@ce,brier=w@bs,joinLoss=w@jo,conditional=v@tr if v.sum()else None,
                            accuracy=w@cl,observed=(w@ys).tolist(),predicted=(w@p).tolist())
        res['members']={k:w@ce for k,w in per.items()}
        return res
    totals={k:int(d.n@v)for k,v in masks.items()}
    scores={}
    for typ in (['pretrain']if written else ['pretrain','cold','adapt']):
        for depth in levels:
            for byte in [False,True]:
                k=typ+'-'+depth+('-q'if byte else '')
                p=probability(d,typ,depth,byte)
                vals=stats(p)
                if depth!='constant':
                    q=probability(d,typ,depth,byte,flip=True)
                    vals['wrongBass']=stats(q)['all']['loss']
                if not written and typ!='pretrain':
                    unseen=stats(probability(d,typ,depth,byte,leave=True))
                    vals['excludedPlayer']=unseen['all']['loss']
                    vals['excludedEntry']=unseen['entry']['loss']
                    vals['excludedMembers']=unseen['members']
                scores[k]=vals
    return dict(totals=totals,scores=scores)

def gate(reports,key,ref,zero=False,written=False):
    def test(split):
        sv=reports[split]['scores']
        a,b=sv[key],sv[ref]
        verdict=dict(loss=a['all']['loss']<b['all']['loss'],brier=a['all']['brier']<=b['all']['brier'])
        if not written:verdict.update(exclusion=a['excludedPlayer']<b['excludedPlayer'])
        if zero:
            verdict.update(bass=a['all']['loss']<a['wrongBass'],rapid=a['rapid']['loss']<b['rapid']['loss'])
            if not written:
                for w in ['12','36']:
                    other=reports[w+split[2:]]['scores']
                    verdict['width'+w]=other[key]['all']['loss']<other[ref]['all']['loss']
        else:
            verdict['entry']=a['entry']['loss']<b['entry']['loss']
            verdict['majority']=sum(a['members'][k]<v for k,v in b['members'].items())>len(a['members'])/2
        return {k:bool(v)for k,v in verdict.items()}
    by={k:test(k)for k in (['test','external']if written else['24-4','24-5'])}
    return dict(vs=ref,passed=all(all(v.values())for v in by.values()),outcomes=by)

def choose(reports,written=False):
    origin='pretrain' if written else 'cold'
    prior=origin+'-constant'
    runs={}
    for depth in ('onset','last','eight'):
        cur=origin+'-'+depth
        for suffix in ('','-q'):
            runs[cur+suffix]=gate(reports,cur+suffix,prior+suffix,depth=='onset',written)
        if all(runs[cur+s]['passed']for s in ('','-q')):prior=cur
        elif depth=='onset':return None,runs
    if not written:
        cur=prior.replace('cold-','adapt-')
        for suffix in ('','-q'):
            runs[cur+suffix]=gate(reports,cur+suffix,prior+suffix)
        if all(runs[cur+s]['passed']for s in ('','-q')):prior=cur
    return prior,runs

def run():
    reports={}
    bank=data('written')
    for part in ['fit','test','external']:
        reports[part]=comparison(Rows(bank,[part]),True)
    for width,rows in data('live').items():
        for w,units in [('fit',['1','2','3']),('4',['4']),('5',['5'])]:
            reports[width+'-'+w]=comparison(Rows(rows,units))
    symbolic,g1=choose(reports,True)
    picked,g2=choose(reports)
    out=dict(method=sha(Path(__file__)),source=sha(D/'trained.json'),reports=reports,
             written=g1,performance=g2,scoreChoice=symbolic,choice=picked)
    dump(D/'results.json',out)
    for name,g in {**g1,**g2}.items():
        if not name.endswith('-q'):print(name,g['passed'],{k:[z for z,r in v.items()if not r]for k,v in g['outcomes'].items()})
    print('selected',symbolic,picked)
    if picked:
        mode,depth=picked.split('-')
        spec=state['transfer']['all'][mode][depth]['byte']
        dump(D/'onset65.json',spec)
        print('entry after moving line',law.forecast('11111111',True),'inside',law.forecast('11111111',False))
if __name__=='__main__':run()
