"""Dry integration with the meter policy. Uses the sealed reader in memory only."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from panel170 import run,L,json,read,cases,continued,Counter
from more170 import TRANSFER
from check170 import pair,report
from contextlib import contextmanager
from unittest.mock import patch

@contextmanager
def common(stats):
    from r122 import speak122
    import dispatch170,couple170
    sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'round169'))
    import fixture169,bar169
    ordinary=speak122.before
    arm=[False]
    def mount(p,i,events):
        value=ordinary(p,i,events)
        if not arm[0] or getattr(p,'window122',None)is None:return value
        return couple170.propose(p,i,events,value)
    def retry(run,args,config,result,solved):
        policies=(bar169,couple170)if arm[0]else (bar169,)
        if arm[0]:
            may=[bool(mod.targets(result[0].right))for mod in policies]
            stats[str(may)]+=1
        return dispatch170.retry(run,args,config,result,solved,policies)
    with patch.object(fixture169,'rehearse',retry),patch.object(speak122,'before',mount),fixture169.rehearsal():
        yield arm

def joined():
    stats=Counter()
    pairs={};replays=[];rows={}
    with common(stats)as arm:
        for j,(label,c)in enumerate([(key,c)for key,c in cases(TRANSFER,1416000,n=4)if c['florid']==1 and key.split('-')[1] in ('0','1')]):
            previous=None
            for n in range(3):
                k=f'{label}-{n}'
                # Two trajectories per new bass, alternate fixed and fresh seeds.
                u=continued(dict(c,seed=c['seed']+(n*500 if j%2 else 0)),previous)
                arm[0]=False;a,_=read(u)
                arm[0]=True;b,fresh=read(u)
                rows[k]=(a,b)
                pairs[k]=pair(k,a,b)
                if pairs[k]['status']=='changed':
                    again,next_after=read(u)
                    assert again==b and fresh==next_after
                    replays.append(k)
                if not fresh:break
                previous=fresh
            print(j,stats,flush=True)
    result=report(pairs)
    run.write(L/'common-joined.json.gz',dict(stats=dict(stats),replays=replays,summary=result,pairs=pairs,rows=rows))
    print(result,replays,flush=True)

MIXED=[
    ('m1','D','3/4','chaconne',67,'D3:53*3 | B2*2 G2*1 | A2*3 | E3*2 C#3:6*1 | D3*3 | B2*2 F#2:6*1 | A2*3 | D3*3'),
    ('m2','Bb','3/4','chaconne',72,'Bb2*6 | G3*3 | D3:6*3 | Eb3*2 F3*1 | C3*3 | A2:6*2 Bb2*1 | F3*3 | Bb2*3'),
    ('m3','F','3/4','passacaille',62,'F3*3 | E3:6*2 D3*1 | Bb2*3 | G2*2 A2:6*1 | C3*3 | G3*3 | C3*3 | F3*3'),
    ('m4','Gm','3/4','chaconne',77,'G2:53*3 | Bb2:6*2 C3*1 | G2*3 | Eb3*3 | A2:6*2 C3*1 | D3:#3*3 | G2*3'),
    ('m5','C','3/4','chaconne',94,'C3*6 | G3*3 | A2*3 | D3*6 | F3*3 | B2:6*3 | G2*3 | C3*3'),
    ('m6','Am','3/4','chaconne',96,'A2*3 | E3*6 | F3*3 | C3*3 | D3*6 | B2:6*3 | E3:#3*3 | A2*3'),
]
def mixed():
    results={};stats=Counter();joint=[]
    with common(stats)as arm:
        for k,c in cases(MIXED,1418500,8):
            if c['florid']!=1:continue
            arm[0]=False;a,_=read(c)
            arm[0]=True
            start=stats['[True, True]']
            b,_=read(c)
            if stats['[True, True]']>start:joint.append(k)
            results[k]=pair(k,a,b)
            if len(results)%10==0:print(len(results),stats,flush=True)
    result=dict(summary=report(results),requests=results,coeligible=joint,stats=dict(stats))
    (L/'common-mixed.json').write_text(json.dumps(result,indent=1))
    print(result['summary'],stats,joint)
def main():
    run.init('165')
    if len(sys.argv)>1:mixed()
    else:joined()
if __name__=='__main__':main()
