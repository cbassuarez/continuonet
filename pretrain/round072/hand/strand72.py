"""Three successive real reader calls, changing one early gesture only."""
from copy import deepcopy
from pathlib import Path
from collections import Counter
import json,sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[1]/'round071/hand'))
from batch71 import (pan,earlier,base,bars,A,B,C,D2,plan,capture,receiver,hits,delta,spec,segment,play)
from proof71 import evidence,pulse
from paired71 import compare
from motion.audit import start
OUT=D.parents[2]/'local/round072/hand'
PREFERRED=[7390021,7390033,7390036,7390040,7390057,7390060,7390070,7390331,7390337,7390343,
           7390351,7390370,7390389,7390395]
def seeds(count):
    return PREFERRED[:count]+list(range(754000,754000+max(count-len(PREFERRED),0)))
def configs(active,middle,last):
    a=plan(8,7318004)
    if active:a.update(stroke=dict(event=1,mode='alternate'))
    b=dict(base(bars(C,D2),1,middle),finish='C3*2 D3:6',continuation=dict(keep=8))
    c=dict(base(bars(A,B),1,last),continuation={})
    return a,b,c
def hand(r):return r['hand']['body']
def first(seed):
    a,b=play(8,7318004,1,'alternate')
    mid=configs(False,seed,1)[1]
    c,d=[capture(dict(mid,continuation=dict(keep=8,after=x['hand'])))for x in (a,b)]
    assert all('error'not in x for x in (a,b,c,d)),(c.get('reason'),d.get('reason'))
    assert c['raw']==d['raw'] and c['rows']==d['rows'] and c['tempo']==d['tempo']
    for k in ('physical','starts','owed','instrument','last','stages'):
        assert hand(c)[k]==hand(d)[k],k
    assert hand(c)['history30'][-8:]==hand(d)['history30'][-8:]
    assert hand(c)['history30'][:8]==hand(a)['history30']
    assert hand(d)['history30'][:8]==hand(b)['history30']
    return a,b,c,d
def full(a,c):
    """Unpruned score-time witness built separately from the committed hand at each cut."""
    from r071 import motif70
    old=hand(a)['physical']
    mid=hand(c)['physical']
    result=deepcopy(a)
    cut=old['cut']
    assert cut==mid['cut']==11520 and hand(c)['starts']==[0]
    result['slots']=a['slots'][:8]+[dict(s,t=s['t']+cut/960)for s in c['slots'][:8]]
    phys=hand(result)['physical']
    phys['cut']+=mid['cut']
    phys['rows']+= [dict(r,tick=r['tick']+cut,end=r['end']+cut)for r in mid['rows']]
    bass,keys,down=motif70.prefix(c['hand'])
    wide=phys['cut']
    ns=sorted((n['tick']-wide,n['end']-wide)for n in phys['rows']if n['track']==2)
    bs=sorted((n['tick']-wide,n['pitch'])for n in phys['rows']if n['track']==0)
    if len(bass)==16:
        assert sorted(keys)==ns and sorted(down)==bs
        assert [(x,m)for x,y,m in bass]==bs
    else:
        assert len(bass)==8 and 'pulse72'not in hand(c) and sorted(down)==bs[-8:]
    return result
def test(v,seed,count,offset):
    from r071 import motif70
    a,b,c,d=first(seed)
    src,tgt=full(a,c),full(b,d)
    tally=Counter()
    n=len(motif70.prefix(c['hand'])[0])
    assert n==(8 if v=='071'else 16)
    assert len(motif70.prefix(d['hand'])[0])==n
    groups=dict(source=[a['raw'],b['raw']],middle=c['raw'],lastBlock=len(hand(c)['physical']['rows']),
                memoryBytes=[len(pan.encode(hand(x)['pulse72']))if 'pulse72'in hand(x)else 0 for x in (c,d)])
    data=seeds(offset+count)[offset:]
    trials=[];changes=[]
    for i,k in enumerate(data):
        r,s=[capture(receiver(x,k))for x in (c,d)]
        tally['seeds']+=1
        if r.get('error')or s.get('error'):
            assert r.get('reason')==s.get('reason')
            tally['refusal']+=1;trials.append([k,'refusal',r.get('reason')]);continue
        if v=='071':
            assert r['raw']==s['raw'] and r['rows']==s['rows'] and not(hits(r)or hits(s))
            tally['same']+=1;trials.append([k,'same',r['raw']]);continue
        for actual,fullpast in ((r,src),(s,tgt)):
            for slot,site in hits(actual).items():
                assert not evidence(actual,slot,site,fullpast)
        if hits(r).get(1):tally['bothCues']+=int(1 in hits(s))
        if r['raw']!=s['raw']:tally['different']+=1
        answer=compare(r,s,1,src,tgt)
        if type(answer)is str:
            tally[answer]+=1;trials.append([k,answer,r['raw'],s['raw']])
        else:
            assert answer['lag']==16
            assert hits(r)[1]['input'][-3]==0 and hits(s)[1]['input'][-3]==1
            assert hand(r)['physical']['tempo']==hand(s)['physical']['tempo']
            def protected(x):
                return [z for z in hand(x)['physical']['rows']if z['track']!=2 or z['tick']<hits(x)[1]['at']]
            assert protected(r)==protected(s)
            tally['accepted']+=1;trials.append([k,'isolated',r['raw'],s['raw']])
            changes.append(dict(seed=k,**answer))
            print('change',seed,k,answer['status'],flush=True)
        if i%8==7:print(i+1,tally,flush=True)
    result=dict(parent=spec(v)['after_sha256'],span=n,middle=seed,configuration=groups,
           counts=tally,accepted=changes,records=trials)
    print(v,seed,groups['memoryBytes'],tally,flush=True)
    (OUT/f'chain-{v}-{seed}-{offset}.json').write_text(json.dumps(result,indent=1)+'\n')
if __name__=='__main__':
    earlier.init(sys.argv[1])
    test(sys.argv[1],*map(int,sys.argv[2:]))
