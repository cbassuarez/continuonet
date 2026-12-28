"""Single-observation interventions on authentic earlier statements, with an intact physical prefix."""
from pathlib import Path
from collections import Counter
from unittest.mock import patch
import json,sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
import returns167 as r

def exercises():
    for name,c,a,b in r.programs():
        if name[-3]!='0' or c['instrument']!='harpsichord':continue
        yield 16,(name,c,a,b)
        n=name.split('-')[0]+'-short-'+name[-1]
        yield 8,(n,dict(c,seed=c['seed']+1100),' '.join(r.words(a)[4:]),' '.join(r.words(b)[:4]))

def probe(p,c):
    prior=c['continuation']['after']['body']['strains']
    keys=prior['recall']['A']['keys']
    for q,v in zip(p['structure'],p['voicelines'],strict=True):
        voice=v.get('speaking')or{}
        start=round(q['t']*960)
        end=round((q['t']+q['d'])*960)
        mpb=p['trajectory'][q['event']]['mpb']
        for t,old,new in voice.get('answers',[]):
            if [t,new]not in [list(a)for a in voice['contacts']]:continue
            matches=[a for a,m in keys if start<=a<end and m==old and abs(t-a)*mpb<.214*960000000]
            if len(matches)==1:yield q['event'],matches[0],t,old,new

def compare(p,z,q,v,t,old,new):
    if any(z[k]!=v[k]for k in ('seed','pause','lower','clock','score','tempo','bass')):return 'structure'
    def prefix(a):
        hand=a['fingering']['assignments']
        return sorted((u['tick'],u['pitch'],u['finger'],min(t,u['end']),str(u.get('transfer')))
                       for u in hand if u['tick']<t)
    f,g=prefix(p),prefix(q)
    if f!=g:
        if '--attack'in sys.argv:return 'earlierHand'
        if [r[:3]+r[4:]for r in f]!=[r[:3]+r[4:]for r in g]:return 'earlierFinger'
        delta=[(u[1],u[3],v[3])for u,v in zip(f,g,strict=True)if u[3]!=v[3]]
        lift=min(k for _,a,b in delta for k in (a,b))
        if sorted(delta)!=sorted([(new,lift,t),(old,t,lift)]):return 'earlierHand'
        import record
        sec=record.clock(p)[1]
        if not 0<sec(t/960)-sec(lift/960)<=.250:return 'otherRelease'
    else:return 'noLift'
    def keys(r):return sorted(m for a,b,m,h in r['notes']if a==t and h==2)
    with_key,without=keys(z),keys(v)
    if new not in with_key or old not in without:return 'notIssued'
    if new in without or old in with_key:return 'notExchange'
    return 'delivered'

def test():
    spec=r.run.init('167')
    from r167 import named167
    from r024.ledger24 import fingerprint
    from panel104 import reading
    import reader
    normal=named167.contacts
    log={}; examples={}; audio={}
    for depth,case in exercises():
        numbers=log.setdefault(str(depth),Counter())
        numbers['readings']+=1
        label=case[0]
        try:
            c,past=r.assemble(case)
            p,z=r.one(c,True)
        except reader.NoReading:
            numbers['refused']+=1
            continue
        after=c['continuation']['after']
        assert after['digest']==fingerprint(after['body'])
        assert len(r.words(case[2]))+len(r.words(case[3]))==depth
        probes=list(probe(p,c))
        if probes:numbers['eligible']+=1
        found=False
        for event,omit,t,old,new in probes:
            hit=[]
            def mask(body,duration,left,width):
                obs=normal(body,duration,left,width)
                if not left<=omit<left+width:return obs
                assert obs.count((omit-left,old))==1
                hit.append((left,width))
                return [w for w in obs if w!=(omit-left,old)]
            try:
                with patch.object(named167,'contacts',mask):q,v=r.one(c)
            except reader.NoReading:
                numbers['declined']+=1
                continue
            assert hit and len(set(hit))==1
            verdict=compare(p,z,q,v,t,old,new)
            numbers[verdict]+=1
            if verdict!='delivered':continue
            _,restored=r.one(c,True)
            assert z==restored and after['digest']==fingerprint(after['body'])
            assert z['midi']!=v['midi']
            numbers['succeeded']+=1;found=True
            def event_notes(data):return [a for a in data['notes']if a[0]==t]
            def lift(data,m):
                marks=[v for u,v,k,h in data['notes']if u<t and k==m and h==2]
                return max(marks)
            start=lift(z,new)
            assert start==lift(v,old) and lift(z,old)>=t and lift(v,new)>=t
            witness=dict(firstChangedRelease=start,steps=depth,previous=r.digest(c),seed=c['seed'],event=event,
                hidden=[omit,old],target=t,pitches=[old,new],pause=z['pause'],tempo=z['tempo'],
                lower=z['lower'],physicalBefore=past['b']['physical'],previousStage=past['a']['midi'],
                handPrefix=True,real=z['midi'],masked=v['midi'],heard=event_notes(z),other=event_notes(v))
            examples[label]=witness
            key=str(depth)
            if key not in audio:
                import record
                audio[key]=dict(label=label,source=case,target=record.clock(p)[1](t/960),earlier=reading(q),current=reading(p))
            break
        if probes and not found:numbers['noIsolatedEffect']+=1
        print(label,numbers,flush=True)
    out=dict(checkpoint=spec['checkpoint'],results=log,examples=examples,selected={k:v['label']for k,v in audio.items()})
    return out,audio

if __name__=='__main__':
    out,audio=test()
    path=D/('at-attack.json'if '--attack'in sys.argv else 'memory.json')
    if '--write'in sys.argv:
        path.write_text(json.dumps(out,indent=1,sort_keys=True)+'\n')
        if '--attack'not in sys.argv:(r.L/'memory.json').write_text(json.dumps(audio))
    assert json.loads(path.read_bytes())==out
    print(out['results'])
