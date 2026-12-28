"""Measure the sounded overlap, with upper, bass and root classes kept distinct."""
from pathlib import Path
from collections import Counter,defaultdict
import json,sys
import numpy as np
D=Path(__file__).resolve().parent
P=D.parent
sys.path.insert(0,str(D))
from listen160 import fetch,recorded,read,digest
from decay116 import measure
from space159 import screen
from inside158 import unpack

def clock(case):
    out={}
    for note,t,u,_ in case['notes']:
        for tick,sec in ((t,note[1]),(u,note[2])):
            assert out.setdefault(tick,sec)==sec
    return out

def meters(row,env,mapping,case):
    # 100 ms sample energy, dry key-down only, 25 ms centers.
    info,bank=env
    s,e=case['slots'][str(row['i'])]
    times=np.arange(s+.0125,e,.025)
    db=np.full((12,len(times)),-150.)
    lower=np.full(len(times),-150.)
    for a,b,m,h in row['all']:
        dur,curve=bank[m]
        age=times-mapping[a]
        ok=(age>=0)&(age<dur)&(times<mapping[b])
        idx=np.rint((age[ok]-.05)/.025).astype(int).clip(0,len(curve)-1)
        z=curve[idx]+info['keys'][m]['peak']
        db[m%12,ok]=np.maximum(db[m%12,ok],z)
        if h==0:lower[ok]=np.maximum(lower[ok],z)
    root,third,fifth=db[row['roles']]
    active=np.maximum.reduce([root,third,fifth])>-55
    def ms(x):return int(np.count_nonzero(x))*25
    out=dict(active=ms(active),fifthOverRoot=ms((fifth>-55)&(fifth>root+12)),
            lowerPresent=ms(lower>-55),overLow=ms((lower>-55)&(fifth>lower+12)&(fifth>-55)),
            overBassClass=ms((fifth>-55)&(fifth>db[row['bass']%12]+12)))
    for d in (8,12,16):
        t=third>=np.maximum(root,fifth)-d
        f=fifth>=np.maximum(root,third)-d
        out['third'+str(d)]=ms(active&~t)
        out['fifth'+str(d)]=ms(active&~f)
        out['both'+str(d)]=ms(active&t&f)
    return out

def diff(x,y):
    return {k:y[k]-x[k]for k in x}

def effects(a,b,env,parentNotes,childNotes,verify158=False):
    by=defaultdict(Counter)
    stats=Counter();charge=Counter();baseline=Counter();changed=Counter()
    hist=defaultdict(Counter)
    duration=[];panels={}
    def counts(e):return {(t,m,h):u for t,u,m,h in e}
    if verify158:past=unpack('158')
    for name,parent in a.items():
        child=b[name]
        changed_here=0
        if parent['slots']:
            oldmap,newmap=clock(parentNotes[name]),clock(childNotes[name])
        totals=Counter()
        stats.update(readings=1)
        charge.update(child.get('failures',[]))
        for proposal in child.get('wishes',{}).values():
            stats.update(proposed=len(proposal))
        for u,v in zip(parent['slots'],child['slots'],strict=True):
            for k in ('i','s','a','b','mpb','roles','grip','bass'):assert u[k]==v[k],k
            f=v['flow']
            assert u['flow']=={k:w for k,w in f.items()if k!='ring160'}
            old=counts(u['all']);now=counts(v['all'])
            assert old.keys()==now.keys()and len(old)==len(u['all'])==len(v['all'])
            assert sorted((t,m,k)for t,_,m,k in u['keys'])==sorted((t,m,k)for t,_,m,k in v['keys'])
            marks=f.get('ring160',[])
            changed_here+=len(marks)
            stats.update(grips=1,issued=int(bool(marks)),strikes=len(v['keys']))
            actual={k:(old[k],now[k])for k in old if old[k]!=now[k]}
            expected={}
            for j,short,long in marks:
                t=f['times'][j-2];m=f['pitches'][j-2]
                dt=v['mpb']/960000
                assert min(now[f['times'][h],f['pitches'][h],2]for h in range(j-2,j+1))>=long
                assert (long-f['times'][j])*dt>=32
                duration.append((long-short)*dt)
                expected[t,m,2]=(short,long)
                stats[('root','third','fifth')[v['roles'].index(m%12)]]+=1
            assert expected==actual and len(expected)==len(marks)
            x=meters(u,env,oldmap,parentNotes[name]);y=meters(v,env,newmap,childNotes[name])
            if verify158:
                target=next(r['support']for r in past[name]['windows']if r['i']==u['i'])
                for i,k in [('active','active'),('third12','thirdBehind'),('fifth12','fifthBehind'),
                            ('both12','together'),('fifthOverRoot','fifthOverBass')]:
                    assert x[i]==target[k],(name,k)
            before,after=[sum(why=='held'for _,_,_,why in screen(z,3))for z in (u,v)]
            assert before+len(marks)==after
            stats.update(heldBefore=before,heldAfter=after)
            baseline.update(x);changed.update(y)
            delta=diff(x,y)
            totals.update(delta)
            if marks:
                variant='rootPosition'if v['roles'][0]==v['bass']%12 else 'inversion'
                for k in (f['mode'],variant):
                    by[k].update(delta)
                    by[k].update(changes=len(marks))
                for k,val in delta.items():hist[k]['increase'if val>0 else 'decrease'if val<0 else 'equal']+=1
        assert bool(changed_here)==(parent['midi']!=child['midi'])
        if changed_here:
            stats.update(changed=1,notes=changed_here)
            panels[name]=totals
    negatives={}
    for k in ('third12','fifth12','both12','fifthOverRoot','overLow','overBassClass'):
        more=lambda x:x<0 if k=='both12'else x>0
        negatives[k]=dict(n=sum(more(t[k])for t in panels.values()),
                    worst=(min if k=='both12'else max)([t[k]for t in panels.values()]+[0]))
    return dict(stats=stats,refusals=charge,earlier=baseline,current=changed,
                delta=diff(baseline,changed),byGroup=dict(by),byGrip=dict(hist),readings=negatives,
                extraMs=[round(float(z),2)for z in np.percentile(duration,[0,10,50,90,100])]if duration else [],
                totalMs=round(sum(duration),2))

def reconcile(v):
    old=recorded('158');new=fetch(v,'on')
    off=fetch(v,'off')
    runs={}
    for g in ('first','level'):
        a=read('158',g);b=read(v,g)
        changed=0
        for n,x in a.items():
            y=b[n]
            if x==y:continue
            assert g=='first'and n in new
            fields={k for k in x if x[k]!=y[k]}
            assert fields<={'midi','windows','attempts'},(n,fields)
            if 'windows'in fields:
                for u,w in zip(x['windows'],y['windows'],strict=True):
                    if u==w:continue
                    keys={k for k in u if u[k]!=w[k]}
                    assert keys<={'chords','keys'},(n,keys)
            changed+=x['midi']!=y['midi']
        runs[g]=dict(n=len(b),changed=changed)
    a=read('158','first')
    b=read(v,'first')
    for n,p in off.items():
        q=new[n]
        assert p['midi']==a[n]['midi']==old[n]['midi']
        assert p['slots']==old[n]['slots']
        assert q['clock']==p['clock']==a[n]['clock']
        assert q['lower']==p['lower']==a[n]['lower']
        assert q['midi']==b[n]['midi']
    from forroom160 import records
    return dict(runs=runs,**effects(old,new,measure(),records('158'),records(v),True))

def write(doc,d,name):
    for k in ('stats','refusals','delta','byGroup','readings','extraMs','totalMs'):
        print(k,doc[k])
    path=d/(name+'.json')
    if not path.exists():path.write_text(json.dumps(doc,indent=1,sort_keys=True)+'\n')
    assert json.loads(path.read_bytes())==doc
if __name__=='__main__':
    v=sys.argv[1]
    write(reconcile(v),P/f'round{v}','exposure')
