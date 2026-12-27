"""One ordinary call per frozen request, no planner patches."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import traceback
import types

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
LOCAL=ROOT/'local/round036/controls'
STRESS=ROOT/'pretrain/round034/stress'
OLD=ROOT/'local/round034/stress/8b73aed4d16c.jsonl'
TRIAL=ROOT/'pretrain/round035/results.json'
CHANGES={255,259,261,263}
PINS={
    STRESS/'replay.py':'4e9f0f5ea0a1d763c0458c13f2ec1862e7794802fb597550775e38948d9606f3',
    OLD:'a4ad412eb1fb95086d73b7297e18bfe2c444cc9dcec35e2bec5a6bcbf27833d5',
    TRIAL:'3b41118887501e8dd6f15da9f53752f5c9e124cb96e5fe540e3844959168b4e3',
}

def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def references():
    assert __debug__ and sys.dont_write_bytecode
    assert all(digest(k)==v for k,v in PINS.items())
    # The player imports a different module called replay.
    api=types.SimpleNamespace(**runpy.run_path(str(STRESS/'replay.py')))
    tasks=list(api.requests())
    header,*rows=map(json.loads, OLD.read_bytes().splitlines())
    assert header['requests']==api.digest(tasks) and len(rows)==len(tasks)==288
    assert all(q==dict(design=r['design'],config=r['config']) for q,r in zip(tasks,rows))
    assert all('reject' not in r['result'] and 'fault' not in r['result'] for r in rows)
    trial=json.loads(TRIAL.read_bytes())
    assert trial['archive']==header['archive']
    cases={r['index']:r for r in trial['cases']}
    assert set(cases)==CHANGES|{243,265}
    assert {i for i,r in cases.items() if r['first']==1}==CHANGES
    assert all(rows[i]['result']['midi']==r['baseline'] for i,r in cases.items())
    expected={i:cases[i]['results'][1] for i in CHANGES}
    assert all(v['selected'] and v['steps']==1 for v in expected.values())
    return api,tasks,header,rows,expected


def retained(p,notes,major):
    """Measure both statements, independently of policy and ground28 flags."""
    out=[]
    assert [i for i,s in enumerate(p['structure']) if s['text']=='763']==[3,8]
    for i in (3,8):
        a,b=p['structure'][i:i+2]
        t,j,z=map(round,[960*a['t'],960*b['t'],960*(b['t']+b['d'])])
        assert (a['b'],b['b'])==(45,44) and j==5760+7680*(i==8)
        assert any(u==j and m==44 and h==0 for u,v,m,h in notes)
        voices=list(map(list,zip(a['voicing'],b['voicing'],strict=True)))
        assert len(voices)==3 and {x%12 for x,y in voices}=={1,6,8}
        held,=[m for m,n in voices if m%12==8]
        upper=[(u,v,m) for u,v,m,h in notes if h==2]
        ties=[[u,v,m] for u,v,m in upper if m==held and u<j<v]
        pcs={m%12 for u,v,m in upper if u<=j+(z-j)//5<v}
        third,other=(0,11) if major else (11,0)
        assert b['degrees'][3]==third
        faults=[]
        if not (third in pcs and other not in pcs):faults.append('third')
        if len(ties)!=1:faults.append('tie')
        if any(y-x!={1:-1 if major else -2,6:-3,8:0}[x%12] for x,y in voices):faults.append('rank')
        def cover(k,left,right):
            return sum(max(0,min(v,right)-max(u,left)) for u,v,m in upper if m==k)
        moving=[[cover(x,t,j),cover(y,j,z)] for x,y in voices if x!=held]
        if any(5*l<j-t or 5*r<z-j for l,r in moving):faults.append('coverage')
        out.append(dict(slot=i,join=j,voices=voices,held=ties[0] if ties else None,
                        moving_ticks=moving,early_fifth=3 in pcs,faults=faults))
    return out


def earlier(api,trial,old,p,notes,decoded,joins):
    from r024.physical.physical24 import analyze
    audit=p['round024']['ground28']
    target=trial['attempts'][-1]
    cut,at=target['cut'],target['original']
    assert target['accepted'] and (cut,at)==(2880,3840)
    assert audit['selected'] and audit['earlier'] is True
    assert (audit['start'],audit['approach'])==(cut,at)
    assert [round(960*s['t']) for s in p['structure'][2:4]]==[cut,at]
    assert all(not j['faults'] for j in joins)
    assert [{k:j[k] for k in ('slot','join','voices','held')} for j in joins]==trial['held']
    assert not p['counterpoint']['parallels'] and not p['counterpoint']['unprepared']
    assert not analyze(p,decoded)['summary']['unresolved_exact']
    def locked(rows,boundary):
        return {(a['tick'],a['track'],a['pitch']):a for a in rows if a['track']!=2 or a['tick']<boundary}
    oldf,newf=old['geometry']['assignments'],json.loads(api.encode(p['fingering']['assignments']))
    before=locked(oldf,cut)
    assert before==locked(newf,cut) and len(before)==audit['pinned']
    a,b=locked(oldf,at),locked(newf,at)
    changed=sorted(k for k in a.keys()&b.keys() if a[k]!=b[k])
    assert len(changed)==trial['earlyChangedFingerRecords']
    prev=set(map(tuple,old['geometry']['notes']))
    now=set(notes)
    assert len(prev-now)==trial['removed'] and len(now-prev)==trial['added']
    def delta(items):
        return [list(n) for n in sorted(items) if n[0]<at or n[3]!=2]
    assert delta(prev-now)==trial['earlyRemoved'] and delta(now-prev)==trial['earlyAdded']
    return dict(cut=cut,approach=at,pinned=len(before),prior_changes=changed,joins=joins,
                removed=delta(prev-now),added=delta(now-prev),assignments=api.digest(newf))


def check(api,i,task,old,trial):
    import reader,keyaudit,substitution15,mr09
    q=task['config']
    p=reader.chains(**q)
    raw=reader.verified36(p)
    notes,tempo,ppq=decoded=keyaudit.decode(raw)
    fingers=p['fingering']['assignments']
    assert ppq==960 and keyaudit.scan(*decoded)['passed']
    assert substitution15.verify(*decoded,fingers)
    assert (q['instrument'],q['school'],q['seed'],q['key'])==(
        p['instrument'],p['round024']['school'],p['seed'],p['key'])
    assert notes==sorted((round(n['on']*960),round(n['end']*960),n['m'],
                          0 if n['bass'] else 1 if n['hand']=='L' else 2) for n in p['actions'])
    assert api.digest(tempo)==old['clock']
    assert api.digest(p['registration'])==old['registration']
    assert api.digest([(s['t'],s['d'],s['b'],s['text']) for s in p['structure']])==old['score']
    assert api.digest([n for n in notes if n[3]!=2])==old['left']
    signs=api.obligations(p,notes)
    assert api.digest(signs)==api.digest(old['signs'])
    assert len(mr09.verify(p,decoded))==sum('extension' in s for s in signs)
    cadences,crossings=api.crossings(p,notes)
    row=dict(index=i,midi=api.hash_bytes(raw),fingers=api.digest(fingers))
    counts=Counter(accepted=1,signs=len(signs),extensions=sum('extension' in s for s in signs),
                   supports=sum(len(s.get('held',())) for s in signs),cadences=len(cadences),
                   contacts=len(notes),sevenths=len(crossings),
                   previous_holds=sum(bool(c['contacts']) for c in old['sevenths']),
                   holds=sum(bool(c['contacts']) for c in crossings))
    joins=[]
    if task['design'].startswith('seventh'):
        joins=retained(p,notes,task['design']=='seventh V')
        assert len(crossings)==len(joins)==2
        for j in joins:
            counts['ranked_complete']+=int(not j['faults'])
            if j['faults']:row.setdefault('incomplete',[]).append([j['join'],j['faults']])
    if trial is not None:
        assert row['midi']==trial['sha256']!=old['midi']
        assert row['fingers']!=old['assignments']
        row['earlier']=earlier(api,trial,old,p,notes,decoded,joins)
        counts.update(changed=1,verified_new_joins=len(joins))
    else:
        assert not p['round024'].get('ground28',{}).get('earlier')
        assert row['midi']==old['midi'] and row['fingers']==old['assignments']
        assert api.digest(dict(notes=notes,tempo=tempo,assignments=fingers))==api.digest(old['geometry'])
        assert api.digest(cadences)==api.digest(old['cadences'])
        assert api.digest(crossings)==api.digest(old['sevenths'])
        counts['identical']=1
    return row,counts


def main():
    player=Path(sys.argv[1]).resolve()
    api,tasks,base,rows,expected=references()
    seal=api.setup(player,tasks)
    assert all(base[k]==seal[k] for k in ('panel','requests','plan','script'))
    assert (player/'r036/manifest.json').is_file()
    pins={str(k.relative_to(ROOT)):digest(k) for k in [*PINS,HERE/'PLAN.md',HERE/'run.py']}
    records=[]
    totals=Counter()
    LOCAL.mkdir(exist_ok=True,parents=True)
    log=LOCAL/(seal['checkpoint'][:12]+'.jsonl')
    with log.open('wb') as f:
        for i,task in enumerate(tasks):
            try:
                row,counts=check(api,i,task,rows[i]['result'],expected.get(i))
                totals.update(counts)
            except Exception:
                row=dict(index=i,error=traceback.format_exc())
                totals['failures']+=1
                print(i,row['error'],flush=True)
            records.append(row)
            f.write(api.encode(row)+b'\n')
            if (i+1)%24==0:
                f.flush()
                print(i+1,task['design'],dict(totals),flush=True)
    details=[r for r in records if set(r)-{'index','midi','fingers'}]
    doc=dict(pins=pins,seal=seal,baseline=base['checkpoint'],summary=totals,cases=details,
             observations=digest(log))
    (HERE/'results.json').write_text(json.dumps(doc,indent=1,default=lambda x:x.item())+'\n')
    assert not totals['failures'] and totals['identical']==284 and totals['changed']==4
    assert totals['previous_holds']==86 and totals['holds']==94 and totals['sevenths']==96
    assert totals['verified_new_joins']==8 and totals['signs']==28 and totals['extensions']==5


if __name__=='__main__':
    main()
