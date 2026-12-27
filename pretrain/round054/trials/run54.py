"""Native transfer. Compare actual windowed contacts with their plain matched reading."""
from pathlib import Path
from collections import Counter
from copy import deepcopy
import gzip,json,sys,traceback
HERE=Path(__file__).resolve().parent
PRE=HERE.parents[1]
OUT=PRE.parent/'local/round054/trials'
sys.path.insert(0,str(PRE/'round042/transfer'))
from run import check,encode,sha,fp,keys,full,init
PIN='5001a9eb9e638da86568614f573221729390240af847a55ffc3df114a1bf9946'

def locked():
    assert sys.dont_write_bytecode and __debug__
    d=json.loads(check(HERE/'frozen.json',PIN))
    check(HERE/'PLAN.md',d['plan'])
    check(HERE/'design.py',d['method'])
    return json.loads(check(HERE/'panel.json',d['panel']))

def variants(route,width):
    from r054 import flow54
    yield 'plain',dict(ending='plain')
    yield 'ordinary',{}
    for mode in (('neighbor','spread','flourish','combined') if route=='single' else ('combined',)):
        yield mode,dict(ending=mode)
    for mode in (('wave','circle','fan')+tuple(x for x in ('arc',) if x in flow54.MODES)
                 if route=='single' else ('wave',)):
        yield mode,dict(stroke=dict(mode=mode,event=0,count=2))
    if route=='lead':
        yield 'over_cut',dict(stroke=dict(mode='wave',event=width-1,count=2))

def span(ns,a,b):
    return [(t,u,m) for t,u,m,h in ns if h==2 and a<=t<b]

def body_check(p,ns,sound,ms,roll):
    """Recover every actual roll strike and the seam between consecutive bars."""
    slots=[]
    seams=[]
    order=[]
    proposals=[]
    rates=[]
    issues=[]
    for s,line in zip(p['structure'],p['voicelines'],strict=True):
        f=line.get('flow54')
        if not f:continue
        i=s['event']
        slots.append(i)
        a,b=round(960*s['t']),round(960*(s['t']+s['d']))
        rows=span(ns,a,b)
        if rows!=span(sound,a,b):issues.append('carried contacts differ')
        if [(t,m) for t,u,m in rows]!=list(zip(f['times'],f['pitches'])):issues.append('roll onset or pitch')
        if not rows or len(rows)!=round(s['d']*f['rate']):issues.append('density')
        if set(s['voicing'])-set(m for t,u,m in rows):issues.append('incomplete grip')
        if any(m%12 not in s['pcs'] and t!=(f.get('outgoing') or {}).get('left') for t,u,m in rows):
            issues.append('off harmony')
        rates.append(f['rate'])
        prior=order[-1] if order else None
        if f.get('from_pitch')!=(prior[2] if prior else None):issues.append('from pitch')
        if prior:
            seams.append(dict(event=i,interval=rows[0][2]-prior[2],gap=ms(prior[0],rows[0][0]),rest=ms(prior[1],rows[0][0])))
        if not f.get('outgoing'):
            cycle=f['cycle']
            if [m for t,u,m in rows]!=[cycle[j%len(cycle)] for j in range(len(rows))]:issues.append('wrong contour')
        if f.get('mode')=='wave':
            pr=f.get('proposal')
            if not pr:issues.append('wave lacks proposal')
            else:
                shapes=['0121','1012','1210','2101']
                if pr['shape'] not in shapes:issues.append('not a wave')
                if not f.get('incoming') and tuple(s['voicing'][int(k)] for k in pr['shape'])!=tuple(f['cycle']):
                    issues.append('wave not realized')
                if not f.get('incoming') and not f.get('outgoing'):
                    expected=f['cycle']
                    if any(m!=expected[k%4] for k,(t,u,m) in enumerate(rows)):issues.append('not repeating')
                proposals.append(pr)
        order.extend(rows)
    if not order and not roll:return None
    if not roll or slots!=list(range(roll['event'],roll['event']+roll['count'])):issues.append('unreported/partial roll')
    gaps=[ms(x[0],y[0]) for x,y in zip(order,order[1:])]
    same=[t for (t,u,m),(a,b,n) in zip(order,order[1:]) if m==n]
    if same and (not roll or roll.get('bridge')!='repeat' or len(same)>1):issues.append('repeated pitch')
    if not gaps or min(gaps)<77 or max(gaps)>236:issues.append('gap')
    return dict(slots=slots,attacks=len(order),gaps=[min(gaps),max(gaps)] if gaps else [],
                rates=rates,seams=seams,issues=issues,proposals=proposals)

def closing_check(p,ns,ms,ending):
    r=p['voicelines'][-1].get('ending54')
    if not (r or ending):return None
    if not r or not ending:return dict(issues=['unreported/absent ending'])
    issues=[]
    s=p['structure'][-1]
    a=round(960*s['t'])
    attacks=span(ns,a,10**12)
    played={(t,m):u for t,u,m in attacks}
    if any((t,m) not in played for t,m in zip(r['times'],r['pitches'],strict=True)):issues.append('missing closing notes')
    settle=r['times'][-1]
    held=[(m,h,u) for t,u,m,h in ns if t<=settle<u]
    grip=set(s['voicing'])
    if not (grip<={m for m,h,u in held if h==2} and (s['b'],0) in {(m,h) for m,h,u in held}):
        issues.append('final grip absent')
    latest=[u for m,h,u in held if h==2 and m in grip or h==0]
    ring=ms(settle,min(latest)) if latest else 0
    if ring<150:issues.append('short ring')
    mode=r['mode']
    if mode!=ending['mode']:issues.append('mode')
    seq=r['pitches']
    onset=r['times'][0]
    old=[(t,m) for t,u,m in r['original']]
    if mode=='spread':
        if seq!=sorted(grip) or sorted((m,u) for t,u,m in attacks)!=sorted((m,u) for t,u,m in r['original']):
            issues.append('changed spread pitches or releases')
        if min(t for t,m in old)!=onset or ms(max(t for t,m in old),settle)<54:issues.append('spread times')
    else:
        if sorted(old)!=sorted((t,m) for t,u,m in attacks if t<onset):issues.append('landing lost')
        if min(r['times'])<=max(t for t,m in old) or seq[-1]!=max(grip):issues.append('delayed motion or return')
        if abs(r['aux']-max(grip)) not in (1,2) or r['aux'] in grip:issues.append('wrong auxiliary')
        if [(t,m) for t,u,m in attacks if t>=onset]!=list(zip(r['times'],seq)):issues.append('unexpected attacks')
        if mode=='neighbor' and len(seq)!=2:issues.append('neighbor count')
        if mode=='flourish' and len(seq)<6:issues.append('flourish count')
        if mode=='combined' and not grip<=set(seq):issues.append('incomplete combined run')
    return dict(mode=mode,added=len(attacks)-len(old),first=ms(a,onset),span=ms(onset,settle),
               ring=ring,outside=sum(m not in grip for _,_,m in attacks),issues=issues)

def trial(cfg,w,route,arm,opts,past):
    import reader,keyaudit,mr09,substitution15
    from r024.ledger24 import fingerprint
    from r029 import join29
    from r044 import back44
    from r042 import memory42
    from r030 import measured30
    keep=w if route=='lead' else None
    kwargs=deepcopy(dict(cfg,**opts))
    if route in ('lead','return_'):kwargs['continuation']=dict(keep=keep,after=deepcopy(past))
    before=fp(kwargs)
    if route=='return_' and not past:return dict(status='no predecessor'),None
    try:
        p=reader.chains(**kwargs)
    except (reader.NoReading,ValueError) as err:
        return dict(status='refused',reason=str(err)[:1400]),None
    finally:assert fp(kwargs)==before,'mutated request'
    tr=p['round024']
    assert tr['school']==cfg['school'] and all(p[k]==cfg[k] for k in ('instrument','key','seed'))
    raw=reader.verified54(p)
    dec=keyaudit.decode(raw)
    ns,tempo,ppq=dec
    rows=p['fingering']['assignments']
    assert ppq==960 and tr['sha256']==sha(raw) and keyaudit.scan(*dec)['passed']
    assert substitution15.verify(*dec,rows) and mr09.verify(p,dec)==p['mr09']['joined']
    assert keys(rows)==ns==sorted((round(r['on']*960),round(r['end']*960),r['m'],
        0 if r['bass'] else 1 if r['hand']=='L' else 2) for r in p['actions'])
    assert len(p['bass'])==w*cfg['passes']+(2 if keep else 1)
    info={}
    after=None
    if route in ('lead','return_'):
        j=tr['join29']
        after=j['after']
        body=after['body']
        assert j['source']==sha(raw) and body['starts'][-1]==0
        assert j['keep']==keep and j['before']==(past or {}).get('digest')
        assert fingerprint(body)==after['digest'] and body['closed']==(keep is None)
        assert j['resolved']==(past['body']['owed'] if past else [])
        physical=body['physical']
        inc,_,owed=join29.portion(p,raw,keep)
        assert keys(inc['rows'])==keys(physical['rows']) and owed==body['owed']
        assert inc['cut']==physical['cut'] and encode(inc['tempo'])==encode(physical['tempo'])
        full(past['body']['physical'] if past else None,physical,j['pause_ms'])
        previous=measured30.checked(past['body'] if past else None)
        assert measured30.checked(body)==(previous+memory42.observations(p,dec))[-16:]
        if past:
            for rank,pitch in j['resolved']:
                assert p['structure'][0]['voicing'][rank]==pitch
                assert any(r['track']==2 and r['tick']==0 and r['pitch']==pitch for r in physical['rows'])
        info=dict(before=j['before'],digest=after['digest'],owed=owed,resolved=j['resolved'],
                  pause=j['pause_ms'],edits=j['edits'])
    else:physical=dict(rows=rows,tempo=tempo,cut=round(960*p['length']))
    sound=keys(physical['rows'])
    assert all(t<u<=physical['cut'] for t,u,m,h in sound)
    needed=join29.sevenths(p,keep)
    joins={}
    for i,rule in needed.items():
        try:join29.complete(p,{i:rule},physical['rows'])
        except (ValueError,AssertionError) as e:joins[i]=str(e) or type(e).__name__
        else:joins[i]=True
    clock=keyaudit.clock(tempo)
    def ms(a,b):return (clock(b)-clock(a))/960000
    perf=tr.get('performance54',{})
    flow=body_check(p,ns,sound,ms,perf.get('roll'))
    closing=closing_check(p,ns,ms,perf.get('ending'))
    one=[]
    for s in p['structure'][:keep]:
        a=round(960*s['t'])
        b=round(960*(s['t']+s['d']))
        hits=span(sound,a,b)
        one.append(dict(a=a,b=b,hits=len(hits),keys=len(set(m for t,u,m in hits)),
                        moves=sum(m!=n for (t,u,m),(v,q,n) in zip(hits,hits[1:]) if t!=v),
                        late=sum(ms(a,t)>240 for t,u,m in hits),
                        outside=sum(m not in s['voicing'] for t,u,m in hits)))
    assert len(one)==(keep or len(p['bass']))
    literal=sorted(x for x in back44.motions(p) if back44.physical(p,x))
    assert reader.verified54(p)==raw
    return dict(status=perf.get('status','unmodified'),midi=sha(raw),fingers=fp(rows),trace=perf,
        registration=fp(p['registration']),bass=fp(p['bass']),clock=tempo,physical=physical,
        info=info,literal=literal,marked=sorted(back44.motions(p)),joins=joins,slots=one,flow=flow,
        ending=closing,structure=p['structure'], lines=[{k:v for k,v in r.items() if k in
        ('prior','action','keys','rank','flow54','ending54')} for r in p['voicelines']],
        parallel=p['counterpoint']['parallels'],unprepared=p['counterpoint']['unprepared']),after

def main():
    panel=locked()
    player=Path(sys.argv[1]).resolve()
    packed=player.with_suffix('.zip')
    pin=sys.argv[2] if len(sys.argv)>2 else sha(packed.read_bytes())
    check(packed,pin)
    init(player)
    OUT.mkdir(exist_ok=True,parents=True)
    result=[]
    for i,j in enumerate(panel):
        past=None
        for route,cfg in j['jobs'].items():
            for arm,opts in variants(route,j['width']):
                try:row,h=trial(cfg,j['width'],route,arm,opts,past if route=='return_' else None)
                except Exception:row,h=dict(status='error',reason=traceback.format_exc()),None
                if route=='lead' and arm=='plain':past=h
                if row['status']=='error' and sum(v['status']=='error' for v in result)<3:
                    print(i,route,arm,row['reason'],flush=True)
                if row.get('flow',{} ) and row['flow']['issues'] or row.get('ending') and row['ending']['issues']:
                    print(i,route,arm,'audit issue',flush=True)
                result.append(dict(row,index=i,arm=arm,route=route,instrument=cfg['instrument'],line=j['line']))
        print(i,len(result),Counter(r['status'] for r in result),flush=True)
    b=encode(dict(lock=PIN,archive=pin,method=sha(Path(__file__).read_bytes()),rows=result))
    file=OUT/(player.name+'.json.gz')
    if file.exists():assert gzip.decompress(file.read_bytes())==b
    else:file.write_bytes(gzip.compress(b,mtime=0))
    print(sha(b))
if __name__=='__main__':main()
