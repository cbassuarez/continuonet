"""Factual isolated hand, slots and rejection reasons. No integrated runtime."""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from exercises import run,L,panel,snap,digest
from contextlib import contextmanager
from unittest.mock import patch
from collections import Counter
import gzip

@contextmanager
def active(mode):
    from r122 import speak122
    from r127 import space127
    import inward,dispatch170
    ordinary=speak122.before
    def propose(p,i,inputs):
        issued=ordinary(p,i,inputs)
        if hasattr(p.env,'try_inner'):return inward.realize(p,i,issued,p.env.try_inner)
        getattr(p,'possible_inner',{}).pop(i,None)
        inward.offer(p,i,issued,mode)
        return issued
    saved=space127.retry
    def rehearse(run,args,config,result,problems):
        primary=saved(run,args,config,result,problems)
        return primary or dispatch170.retry(run,args,config,result,None,(inward,))
    with patch.object(speak122,'before',propose),patch.object(space127,'retry',rehearse):yield

def measure(c):
    import reader,keyaudit
    try:p=reader.chains(**c)
    except ValueError as e:return dict(error=str(e)[:160])
    q,_=snap(p,c)
    issued,tempo,_=keyaudit.decode(reader.verified24(p))
    q['raw']=issued
    q['cadences']=digest(p.get('cadence_pairs'))
    q['changes']=[]
    for i,r in enumerate(p['voicelines']):
        label=r.get('sparse_inner')
        if not label:continue
        assert i==label['slot']
        if label['kind']=='diminution':assert r.get('division_verified')
        if r.get('fork'):
            from assess14 import checkrow
            checkrow(issued,r)
        for t,u,m,n in label['changes']:
            assert (t,u,n,2)in issued and (t,u,m,2)not in issued
        q['changes'].append(label)
    return q

def verify(old,new):
    if 'error'in old or 'error'in new:
        assert old.get('error')==new.get('error')
        return 'failed'
    for key in ('seed','n','lower','tempo','bass','positions','lhTurns','cadences','wanted','hits'):
        assert old[key]==new[key],key
    if old['midi']==new['midi']:
        assert not new['changes']
        return 'same'
    assert len(new['changes'])==1
    m=new['changes'][0]
    changed={(t,u,x,2):y for t,u,x,y in m['changes']}
    projected=sorted((t,u,changed.get((t,u,x,h),x),h)for t,u,x,h in old['raw'])
    assert projected==sorted(map(tuple,new['raw']))
    s=new['slots'][m['slot']]
    for t,u,x,y in m['changes']:
        assert x%12 not in s['pcs']
        assert (y-s['bass'])%12 not in ({7}if s['role']in ('6','63')else{8,9})
    for before,after in zip(old['slots'],new['slots'],strict=True):
        if before['i']!=m['slot']:
            assert before['fingers']==after['fingers']
            continue
        assert [x[0]for x in before['groups']]==[x[0]for x in after['groups']]
        assert before['grip']==after['grip']
        assert not s['omit']and not s['denied']
    return m['form']

def main(name='dev',mode='test',n='8'):
    spec=run.init('165')
    import inward
    inputs=list(panel(name,int(n)))
    rows={};tally=Counter()
    for j,(key,c)in enumerate(inputs):
        inward.audit.clear()
        old=measure(c)
        with active(mode):new=measure(c)
        status=verify(old,new)
        if status not in ('failed','same'):
            with active(mode):again=measure(c)
            assert again['midi']==new['midi'] and again['finger']==new['finger']
        rows[key]=dict(status=status,counts=dict(inward.audit),
                       changes=new.get('changes'),old=old if status!='same'else None,new=new)
        tally[status]+=1
        if (j+1)%8==0 or j+1==len(inputs):
            print(j+1,dict(tally),flush=True)
            run.write(L/f'{name}-{mode}.json.gz',dict(rows=rows,inputs=digest(inputs),parent=spec['after_sha256']))
if __name__=='__main__':main(*sys.argv[1:])
