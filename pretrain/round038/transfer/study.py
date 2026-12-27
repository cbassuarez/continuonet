"""R036 baseline and R037 isolated witnesses on the frozen R038 transfer exercises."""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace
import json
import os
import runpy
import sys
import traceback

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
LOCAL=ROOT/'local/round038/transfer'
PLAYER=ROOT/'local/round036/player-cda27cae649a'
SOURCE=ROOT/'pretrain/round037/settled/check.py'
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS','MKL_NUM_THREADS'):
    os.environ[k]='1'


def digest(data):
    return sha256(data).hexdigest()


def encode(obj):
    return json.dumps(obj,sort_keys=True,allow_nan=False,default=lambda x:x.item()).encode()


def fingerprint(obj):
    return digest(encode(obj))


def checked(path,checksum):
    data=path.read_bytes()
    assert digest(data)==checksum,path
    return data


def frozen():
    assert __debug__ and sys.dont_write_bytecode
    ref=json.loads(checked(HERE/'frozen.json','f513f270e60d37c1539b6685cd4e1c7f8f95ed80773ecf6655726a6dca914f13'))
    checked(HERE/'PLAN.md',ref['plan'])
    checked(HERE/'freeze.py',ref['method'])
    for name,want in ref['sources'].items():checked(HERE.parents[1]/('round'+name+'.json'),want)
    return json.loads(checked(HERE/'panel.json',ref['panel']))


def init(player=PLAYER):
    manifest=player/f'r{player.parent.name[-3:]}/manifest.json'
    seal=json.loads(manifest.read_bytes())
    assert seal['sha256'].startswith(player.name.split('-')[-1])
    assert fingerprint(seal['files'])==seal['sha256']
    for name,need in seal['files'].items():checked(player/name,need)
    os.chdir(player)
    sys.path.insert(0,str(player))
    import reader
    assert Path(reader.__file__).parent==player


checked(SOURCE,'744295cc188dab1ef5818131b376d73182fd5d4498b6699081e535917bc54e74')
settled=SimpleNamespace(**runpy.run_path(str(SOURCE)))
need=settled.need
ticks=settled.ticks


def targets(item):
    n=len(item['cfg']['text'].replace('|',' ').split())
    count=item['cfg']['passes']
    for k in range(count):
        clause='return' if k<count-1 else 'pre-ending' if 'finish' in item['cfg'] else 'terminal'
        yield (k+1)*n-1,clause


def inspect(item,p,raw):
    """R035 panel metrics with the new key roots and explicit slot identities."""
    ns,_,ppq=raw
    assert ppq==960
    root={'Cm':7,'Em':11,'Gm':2}[item['cfg']['key']]
    third=4 if item['degree']=='V' else 3
    step={0:0,5:third-5,10:-3}
    rows=[]
    for i,clause in targets(item):
        a,b=p['structure'][i-1:i+1]
        t,j,z=[round(v*ppq) for v in (a['t'],b['t'],b['t']+b['d'])]
        assert a['b']==b['b']+1 and b['b']%12==root and i==b['event']
        assert set(a['degrees'])=={7,6,3} and set(b['degrees'])=={8,5,3}
        assert b['degrees'][3]==(root+third)%12
        old,new=a['voicing'],b['voicing']
        desired=[m+step[(m-root)%12] for m in old]
        held,=[m for m in old if m%12==root]
        active={m for x,u,m,h in ns if h==2 and x<=j+(z-j)//5<u}
        pcs={(m-root)%12 for m in active}
        def cover(m,l,r):
            return sum(max(0,min(u,r)-max(x,l)) for x,u,k,h in ns if m==k and h==2)
        faults=[]
        if not any(x==j and m==b['b'] and h==0 for x,u,m,h in ns):faults.append('bass')
        if list(new)!=desired:faults.append('ranks')
        if not any(h==2 and m==held and x<j<u for x,u,m,h in ns):faults.append('tie')
        if third not in pcs or 7-third in pcs:faults.append('third')
        if any(5*cover(m,t,j)<j-t or 5*cover(v,j,z)<z-j
               for m,v in zip(old,desired,strict=True) if m!=held):faults.append('coverage')
        reservation=p['voicelines'][i-1].get('reserved28')
        explicit=reservation==held and i-1 in p['round024'].get('ground28',{}).get('held',())
        via='reserved' if explicit else 'unreserved'
        rows.append(dict(slot=i,clause=clause,errors=faults,source=via,
                         exact_probe=set(new)<=active,held=held,arrival=j,
                         active=any(n['hand']=='R' and j<=ticks(n)[0]<z and
                                    n['kind'] not in ('place','spread','resolution') for n in p['actions'])))
    return rows


def original(p,row,raw):
    """R037 gate. Permit the independently checked literal hold in an unreserved score."""
    import keyaudit
    i=row['slot']
    if row['source']=='reserved':
        g=settled.original(p,i,raw)
        need(row['exact_probe'],'early grip')
        return g
    s=p['structure'][i]
    t,z=[round(v*960) for v in (s['t'],s['t']+s['d'])]
    check=t+(z-t)//5
    need(i not in p['round024']['omit'],'omitted')
    need(i+1<len(p['structure']) and not s['part'] and tuple(p['bass'][s['event']][1:3])==(s['t'],s['d']),'terminal or divided')
    need(not any(h['start']<=s['t']<h['arrival'] for h in p['cadential']['hemiolas']),'hemiola')
    need(not any(c['arrival']==i and c['kind']=='phrygian' for c in p['cadential']['cadences']),'marked close')
    approach=p['structure'][i-1]
    kept=row['held']
    need(not row['errors'] and kept in approach['voicing'] and kept in s['voicing']
         and kept%12==s['b']%12,'literal hold')
    line=p['voicelines'][i]
    need(line['action']=='base' and not line.get('prior') and
         not {'grip04','fork','mr04','handoff','clausula09','onsets'}&line.keys() and
         line.get('close07',{}).get('result')!='played','committed line')
    sounding=[a for a in p['actions'] if ticks(a)[0]<z and ticks(a)[1]>t]
    right=[a for a in sounding if a['hand']=='R']
    fresh=[a for a in right if ticks(a)[0]>=t]
    held=[a for a in right if ticks(a)[0]<t]
    bass=[a for a in sounding if a['bass'] and ticks(a)[0]==t and a['m']==s['b']]
    need(len(held)==1 and held[0]['m']==kept and len(fresh)==2 and len(bass)==1,'two moving voices and one tie')
    need(all(a['i']==i and a['kind'] in ('place','spread','resolution') for a in fresh),'occupied')
    need(all(x<=check<y for x,y in map(ticks,right+bass)),'early chord')
    need(row['exact_probe'],'early grip')
    by_pc={a['m']%12:a for a in fresh}
    need(set(by_pc)=={s['degrees'][3],s['degrees'][5]},'destinations')
    time=keyaudit.clock(raw[1])
    scale=time(t+1)-time(t)
    assert time(z)-time(t)==scale*(z-t)
    return SimpleNamespace(s=SimpleNamespace(**s),t=t,z=z,check=check,time=time,scale=scale,
        moving={d:by_pc[s['degrees'][d]] for d in (3,5)},held=held[0],bass=bass[0],slot=i)


def route(item,p,raw,g,direction,role):
    import assess10,keyaudit
    out=dict(role=role,sign=direction)
    try:
        q,notes=settled.propose(p,g,role,direction)
        out['proposed']=True
        out['proposal']=notes
        orig=(*ticks(g.moving[role]),g.moving[role]['m'],2)
        data=assess10.encode(q)
        decoded=keyaudit.decode(data)
        need(keyaudit.scan(*decoded)['passed'],'key audit')
        f,h=settled.pin(q,orig,notes,decoded)
        settled.validate(p,q,g,orig,notes,raw,data)
        after=inspect(item,q,decoded)
        need(all(not r['errors'] for r in after),'another cadence')
    except settled.Decline as exc:
        return dict(out,refused=str(exc))
    except (ValueError,AssertionError) as exc:
        return dict(out,refused='native '+type(exc).__name__+' '+str(exc)[:115])
    settled.negative(p,q,g,orig,notes,raw,data)
    assert (notes[1][2]-notes[0][2])*direction in (1,2)
    return dict(out,midi=digest(data),notes=notes,fingers=[f,h],adjacent=h-f==direction,
                assignments=fingerprint(q['fingering']['assignments']))


def source(p,data):
    import keyaudit,mr09,substitution15
    raw=keyaudit.decode(data)
    assert mr09.verify(p,raw)==p['mr09']['joined']
    assert keyaudit.scan(*raw)['passed']
    assert substitution15.verify(*raw,p['fingering']['assignments'])
    assert raw[0]==sorted((*ticks(n),n['m'],0 if n['bass'] else 1 if n['hand']=='L' else 2)
                         for n in p['actions'])
    return raw


def one(task):
    import reader
    index,item=task
    cfg=item['cfg']
    out=dict(index=index,design=item['design'],key=cfg['key'],instrument=cfg['instrument'],
             degree=item['degree'],seed=cfg['seed'],school=cfg['school'])
    try:
        p=reader.chains(**cfg)
    except reader.NoReading as exc:
        return dict(out,reason=exc.args,slots=[dict(slot=i,clause=c,declined='NoReading') for i,c in targets(item)])
    data=reader.verified36(p)
    raw=source(p,data)
    rows=inspect(item,p,raw)
    clean=all(not r['errors'] for r in rows)
    out.update(upper=[r for r in p['fingering']['assignments'] if r['track']==2],
               left=fingerprint([r for r in p['fingering']['assignments'] if r['track']!=2]),
               registration=fingerprint(p['registration']),structure=fingerprint(p['structure']),
               midi=digest(data),clock=fingerprint(raw[1]),fingers=fingerprint(p['fingering']['assignments']),
               omit=p['round024']['omit'],clean=clean,slots=rows)
    for r in rows:
        if r['clause']=='terminal':
            r['declined']='terminal'
        elif not clean:
            r['declined']='incomplete reading'
        else:
            try:g=original(p,r,raw)
            except settled.Decline as exc:
                r['declined']=str(exc)
                continue
            r['grip']=dict(t=g.t,z=g.z,scale=g.scale,held=g.held['m'],
                           fingers=[(*ticks(g.moving[k]),g.moving[k]['m']) for k in (3,5)])
            r['attempts']=[route(item,p,raw,g,d,role) for role in (5,3) for d in (-1,1)]
    assert reader.verified36(p)==data and out['fingers']==fingerprint(p['fingering']['assignments'])
    return out


def trial(task):
    try:return one(task)
    except Exception:
        index,item=task
        return dict(index=index,failure=traceback.format_exc(),slots=[
            dict(slot=i,clause=c,declined='unverified') for i,c in targets(item)])


def main():
    items=frozen()
    assert len(items)==96
    archive=PLAYER.with_suffix('.zip')
    checked(archive,'1381c4849d4257bfe8f5f8aafb67e65f43bcc8429a8dae0976a691e6e0ebc8c6')
    LOCAL.mkdir(parents=True,exist_ok=True)
    pins={str(src.relative_to(ROOT)):digest(src.read_bytes()) for src in (
        archive,SOURCE,HERE/'frozen.json',HERE/'panel.json',HERE/'study.py')}
    results=[]
    with ProcessPoolExecutor(max_workers=2,initializer=init) as pool:
        for i,row in enumerate(pool.map(trial,enumerate(items))):
            assert row['index']==i
            results.append(row)
            if (i+1)%16==0:print('checked',i+1,flush=True)
    assert sum(len(row['slots']) for row in results)==240
    raw=encode(dict(pins=pins,results=results))
    dest=LOCAL/'observations.json'
    if dest.exists():assert dest.read_bytes()==raw
    else:dest.write_bytes(raw)
    failures=[row['failure'] for row in results if 'failure' in row]
    if failures:raise AssertionError((len(failures),failures[0]))
    print('Verified archive and observations',digest(raw))


if __name__=='__main__':
    main()
