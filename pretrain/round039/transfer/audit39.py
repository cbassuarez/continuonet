"""Independent paired inspection of decoded R038 and R039 readings on the locked exercises."""
from collections import Counter
from pathlib import Path
import json
import sys
import traceback
sys.path.insert(0,str(Path(__file__).resolve().parent))
from capture import FREEZE, HERE, LOCAL, PINS, digest, fp, jobs

SLOTS=(6,13,20)
BASIC=('place','spread','resolution')


def tick(s):
    return round(s['t']*960)


def phase(job,i):
    if i!=20:return 'return'
    return 'pre-ending' if 'finish' in job['cfg'] else 'terminal'


def inspect(job,p):
    """R035 rank, tie, third and coverage proof on every written position, including the last."""
    if p['status']!='played':
        return dict(status=p['status'],complete=False,reason=p.get('reason',p.get('error')),joins=[])
    key=job['cfg']['key']
    root={'Cm':7,'Dm':9,'Am':4,'Gm':2}[key]
    third=4 if job['degree']=='V' else 3
    steps={0:0,5:third-5,10:-3}
    ns=p['notes']
    assert len(p['structure'])==21+int('finish' in job['cfg'])
    assert p['score']['seed']==job['cfg']['seed'] and p['score']['key']==key
    assert p['fingers']==fp(p['assignments'])
    rows=[]
    for i in SLOTS:
        a,b=p['structure'][i-1:i+1]
        start,join,stop=tick(a),tick(b),round(960*(b['t']+b['d']))
        assert a['b']==b['b']+1 and b['b']%12==root
        assert a['degrees']=={'7':root,'6':(root+10)%12,'3':(root+5)%12}
        assert b['degrees']=={'8':root,'5':(root+7)%12,'3':(root+third)%12}
        src,dst=a['voicing'],b['voicing']
        assert len(src)==len(dst)==3 and src==sorted(src) and dst==sorted(dst)
        target=[m+steps[(m-root)%12] for m in src]
        fixed,=[m for m in src if m%12==root]
        def grip(t):
            return {m for x,y,m,h in ns if h==2 and x<=t<y}
        def cover(m,l,r):
            return 5*sum(max(0,min(y,r)-max(x,l)) for x,y,k,h in ns if k==m and h==2)>=r-l
        early=start+(join-start)//5
        probe=join+(stop-join)//5
        sounding=grip(probe)
        pcs={(m-root)%12 for m in sounding}
        reach=[(x,y) for x,y,m,h in ns if h==2 and m==fixed]
        issues=[]
        if not all(any(x==t and m==key and h==0 for x,y,m,h in ns)
                   for t,key in ((start,a['b']),(join,b['b']))):issues.append('bass')
        if dst!=target:issues.append('ranks')
        if not any(x<join<y for x,y in reach):issues.append('tie')
        if third not in pcs or 7-third in pcs:issues.append('third')
        if any(not cover(m,start,join) or not cover(k,join,stop)
               for m,k in zip(src,target,strict=True) if m!=fixed):issues.append('coverage')
        if any(x<start and probe<y for x,y in reach):mode='earlier_through_probe'
        elif any(x<start and join<y for x,y in reach):mode='earlier_short'
        elif any(x<join<y for x,y in reach):mode='from_seventh'
        elif any(x<join<y and m%12==root and h==2 for x,y,m,h in ns):mode='other_octave'
        elif any(join<=x<=probe for x,y in reach):mode='renewed'
        else:mode='released'
        rows.append(dict(slot=i,kind=phase(job,i),issues=issues,mode=mode,
                         extendable=any(x<start and early<y<=join for x,y in reach),
                         approach_probe=set(src)<=grip(early),target_probe=set(target)<=sounding,
                         held=fixed,prior=start,join=join,probe=probe))
    return dict(status='played',midi=p['midi'],fingers=p['fingers'],joins=rows,
                complete=all(not v['issues'] for v in rows),native=p['complete'],
                active=sum(n['hand']=='R' and n['kind'] not in BASIC for n in p['actions']),
                right=sum(h==2 for x,y,m,h in ns),omit=p['omit'])


def prove(old,new,x,y):
    """Derive the differing contact first. Only then compare with the candidate log."""
    g=new['ground']
    first=old['ground']['faults'][0]['slot']
    assert first+1 in SLOTS and first==g['faults'][0]['slot']
    start=tick(old['structure'][first])
    join=tick(old['structure'][first+1])
    probe=join+round(960*old['structure'][first+1]['d'])//5
    assert g['start']==start and g['selected'] and not old['ground']['selected']
    assert old['clock']==new['clock'] and old['score']==new['score']
    assert old['structure'][:first]==new['structure'][:first]
    assert [(s['b'],s['t'],s['d'],s['degrees'],s['event']) for s in old['structure']]==[
            (s['b'],s['t'],s['d'],s['degrees'],s['event']) for s in new['structure']]
    def fixed(p):
        return [n for n in p['actions'] if n['hand']!='R' or round(n['on']*960)<start]
    old_keys,new_keys=fixed(old),fixed(new)
    (a,b),=[(a,b) for a,b in zip(old_keys,new_keys,strict=True) if a!=b]
    assert a['hand']=='R' and not a['bass'] and a['i']<first and b['through']>=first+1
    assert dict(a,end=b['end'],through=b['through'])==b
    on,off,release=[round(960*v) for v in (a['on'],a['end'],b['end'])]
    assert on<start<start+(join-start)//5<off<=join<probe<release
    m=a['m']
    assert m in old['structure'][first]['voicing'] and m%12==new['structure'][first+1]['b']%12
    assert m in new['structure'][first]['voicing'] and m in new['structure'][first+1]['voicing']
    for p,end in ((old,off),(new,release)):
        assert [on,end,m,2] in p['notes']
        assert [n for n in p['notes'] if n[3]!=2]==[n for n in old['notes'] if n[3]!=2]
    def keyed(p):
        rows=p['assignments']
        mapped={(n['tick'],n['pitch'],n['track']):n for n in rows}
        assert len(mapped)==len(rows)
        return mapped
    ka,kb=keyed(old),keyed(new)
    locked=lambda hand:{k:r for k,r in hand.items() if k[0]<start or k[2]!=2}
    before,after=locked(ka),locked(kb)
    prev=before[on,m,2]
    assert 'transfer' not in prev and prev['end']==off
    before[on,m,2]=dict(prev,end=release)
    assert before==after
    expected=dict(tick=on,original=off,end=release,pitch=m,finger=prev['finger'],
                  approach=first,slot=a['i'],join=join)
    assert g['continued39']==expected
    assert y['complete'] and new['complete'] is True
    assert not any(new[k] for k in ('unresolved','parallels','unprepared'))
    assert all(not d['faults'] for d in new['details'])
    assert all(n['i'] not in new['omit'] or n['hand']!='R' or n['kind'] in BASIC for n in new['actions'])
    def changes(p,q):
        return {tuple(n) for n in p['notes']}-{tuple(n) for n in q['notes']}
    def right(p):
        return Counter(n['i'] for n in p['actions'] if n['hand']=='R')
    delta={i:right(new)[i]-right(old)[i] for i in range(len(new['structure'])) if right(new)[i]!=right(old)[i]}
    return dict(**expected,start=start,probe=probe,earlier_positions=first-a['i'],
                left=sum(k[2]!=2 for k in before),earlier_right=sum(k[2]==2 for k in before),
                previous_source=old['ground']['source']==old['midi'],delta_attacks=delta,
                added=len(changes(new,old)),removed=len(changes(old,new)),
                added_omissions=sorted(set(new['omit'])-set(old['omit'])),
                changed_assignments=sum(ka[k]!=kb[k] for k in ka.keys()&kb.keys() if k[0]>=start),
                changed_fingers=sum(ka[k]['finger']!=kb[k]['finger'] for k in ka.keys()&kb.keys() if k[0]>=start),
                route_failures=[v['reason'] for v in g['refusals']])


def compare(i,job,meta,a,b):
    assert a['index']==b['index']==i
    x,y=inspect(job,a),inspect(job,b)
    r=dict(index=i,design=job['design'],degree=job['degree'],depth=meta['depth'],
           instrument=job['cfg']['instrument'],seed=job['cfg']['seed'],old=x,new=y)
    if 'error' in (x['status'],y['status']):
        r['error']='reading error'
        return r
    if 'played' not in (x['status'],y['status']):
        r['same_decline']=a==b
        return r
    if x['status']!=y['status']:return r
    assert a['model']=='R038' and b['model']=='R039'
    r['midi_changed']=x['midi']!=y['midi']
    r['fingers_changed']=x['fingers']!=y['fingers']
    r['tagged']='continued39' in b['ground']
    try:
        assert r['midi_changed']==r['fingers_changed']==r['tagged']
        if r['tagged']:
            r['proof']=prove(a,b,x,y)
        else:
            assert a['actions']==b['actions'] and a['structure']==b['structure']
            assert a['assignments']==b['assignments'] and a['score']==b['score']
            assert a['clock']==b['clock'] and x==y
    except Exception:r['error']=traceback.format_exc()
    if not y['complete']:
        r['remaining']=dict(faults=b['ground'].get('faults'),failures=b['ground'].get('refusals'))
    return r


def load(panel,pins):
    series=[]
    for name,h in PINS.items():
        file=LOCAL/(name.split('/')[-1]+'.json')
        data=file.read_bytes()
        doc=json.loads(data)
        assert doc['archive']==h and doc['panel']==panel and doc['method']==pins['capture']
        assert len(doc['results'])==96
        series.append(doc['results'])
        pins[name]=dict(archive=h,results=digest(data))
    return series


def main():
    panel,manifest=jobs()
    pins=dict(panel=manifest['panel'],freeze=FREEZE,verify=digest(Path(__file__).read_bytes()),
              capture=digest((HERE/'capture.py').read_bytes()))
    aa,bb=load(manifest['panel'],pins)
    results=[]
    for i,(job,a,b) in enumerate(zip(panel,aa,bb,strict=True)):
        try:r=compare(i,job,manifest['designs'][job['design']],a,b)
        except Exception:r=dict(index=i,error=traceback.format_exc())
        if r.get('error'):print(i,r['error'])
        results.append(r)
    out=json.dumps(dict(pins=pins,results=results),sort_keys=True,allow_nan=False).encode()
    (LOCAL/'pairs.json').write_bytes(out)
    print('pairs',digest(out),'changes',[r['index'] for r in results if r.get('midi_changed')])
    assert all('error' not in r for r in results)


if __name__=='__main__':main()
