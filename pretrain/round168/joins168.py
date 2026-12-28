"""Join the actual first three spins, return once with an earlier spin and keep playing."""
from pathlib import Path
from collections import Counter
import json,sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from play168 import play,mount,L,SOURCE,compact
from study168 import profile,digest


def witness(chain,cfg,r,p):
    import reader,keyaudit,substitution15,figcheck
    from r029 import join29
    from r029.contact import contact29 as contact
    hand=r['join29']
    assert hand['before']==(cfg['continuation']['after']or{}).get('digest')
    assert hand['keep']==cfg['continuation']['keep'] and r['seed']==p['seed']==cfg['seed']
    cut=hand['keep']
    inc,last,owed=join29.portion(p,reader.verified24(p),cut)
    body=hand['after']['body']
    assert last==body['last'] and owed==body['owed']
    if not body['closed']:assert join29.state_of(hand['after'])==body
    part=body['physical']
    # Long enough statements that native memory prunes the previous statement.
    assert body['starts']==[0] and part['cut']==inc['cut']
    assert len(part['rows'])==len(inc['rows'])==hand['notes']
    assert sorted(map(contact._note,part['rows']))==sorted(map(contact._note,inc['rows']))
    assert contact._valid(part)
    nextpart=contact._join(chain,inc,hand['pause_ms'],part['rows'])
    assert contact._valid(nextpart)
    assert nextpart['rows'][:len(chain['rows'])]==chain['rows']
    a,b=map(lambda x:round(p['bass'][x][1]*960),(3,4))
    left=[contact._note(n)for n in part['rows']if n['track']!=2]
    left_fingers=[n for n in part['rows']if n['track']!=2]
    assert any(m==41 and t==a and k==0 for t,u,m,k in left)
    assert any(m==46 and t==b and k==0 for t,u,m,k in left)
    start=round(p['bass'][(hand['keep']or len(p['bass']))-1][1]*960)
    exits=[n for n in part['rows']if n['end']>start]
    proof=figcheck.check(p['expanded'],p['sig'],p['events'],.01)
    assert not proof['misses'] and proof['bass']['pitches_and_onsets_match']
    data=compact(r,p)
    result=dict(**data,**profile(data['rows'],data['length'],41),issued=hand['notes'],
        requested=cfg['seed'],pause=hand['pause_ms'],retained=owed,released=hand['resolved'],
        roles=[s['role']for s in p['structure']if cut is None or s['event']<cut],
        registered=digest([(m,o)for m,t,u,o in r['notes']if cut is None or t<r['bass'][cut]-.01]),
        left=digest(left),left_fingers=digest(left_fingers),
        left_at_f=[n for n in left_fingers if n['tick']<b and n['end']>a],
        exit=exits,exit_left=[n for n in exits if n['track']!=2],cut=part['cut'],
        kept=hand['keep'],edits=hand['edits'],history=hand['after']['digest'],before=hand['before'])
    return nextpart,result


def run(v,mode):
    spec,fn=mount(v,staged=mode=='staged')
    traffic=json.loads(SOURCE.read_bytes())
    numbers=[0,1,2,1,3,4,5,0]
    out=[];prev=None;chain=dict(rows=[],cut=0,tempo=[])
    for j,n in enumerate(numbers):
        c=traffic['jobs'][n]
        cfg=dict(c,continuation=dict(after=prev,keep=8))
        old=digest(cfg)
        r,p=play(fn,cfg)
        if p is None:raise ValueError(r)
        assert old==digest(cfg)
        chain,d=witness(chain,cfg,r,p)
        if j<3:assert r['sha256']==traffic['replies'][n]['sha256']
        out.append(d)
        prev=r['join29']['after']
        print(v,mode,j,d['seed'],d['grip'],d['five'],d['six'],d['issued'],d['pause'],flush=True)
    path=L/f'joined-{v}-{mode}.json'
    path.write_text(json.dumps(dict(calls=out,count=len(chain['rows']),witness=digest(chain)),indent=1))
    print(len(chain['rows']),flush=True)

if __name__=='__main__':run(*sys.argv[1:])
