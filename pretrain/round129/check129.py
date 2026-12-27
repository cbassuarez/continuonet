"""The previous phrase is an immutable hand, never re-seeded to win the return."""
from pathlib import Path
from hashlib import sha256
from copy import deepcopy
from collections import Counter
import sys,json

D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent/'round104'))
from panel104 import run,verify
BASE= dict(key='C',bpm=76,meter='3/2',passes=1,instrument='harpsichord',timing='micro',closing='key',style='sarabande',school='diruta',florid=.75)
LEADS=['C3*2 E3:6*2 F3*2 D3*2 G2*2 C3*2','C3*2 G2*2 A2*2 F2*2 G2*2 C3*2','A2*2 F3*4 C3*2 G2*4','D3*2 G2*4 E3*2 F3*2 C3*2']
ENDS=[('ninth','G2*2 C3:9-8*4'),('fourth','C3*2 G2:4-3*4'),('seventh','G2*2 A2:7-6*4'),('sixth','F3*2 C3:6-5*4'),('plain','G2*2 C3*4'),('move','F3*2 G2:7*2 C3*2'),('six','C3*2 G2:5-6*4')]
TAIL=' F3*2 D3*2 E3:6*2 F3*2 G2*4 C3*6'
def example():
    data=(L/'import/request.json').read_bytes()
    assert sha256(data).hexdigest()=='afd1cc445d713c30c8717b78e19f246e72a269c7c1c8dab085759687cda5a142'
    return json.loads(data)

def reserve(minor=False):
    """Different keys, tunes, registers and bar lengths. These are synthetic controls."""
    versions=[('F', 'F3 G3 A3 Bb3 C3 D3 E3'),('G','G2 A2 B2 C3 D3 E3 F#3'),
              ('D', 'D3 E3 F#3 G3 A3 B3 C#4'),('A','A2 B2 C#3 D3 E3 F#3 G#3')]
    if minor:
        versions=[('Dm','D3 E3 F3 G3 A2 Bb2 C3'),('Em','E3 F#3 G3 A3 B2 C3 D3'),
                  ('Am','A2 B2 C3 D3 E3 F3 G3'),('Cm','C3 D3 Eb3 F3 G2 Ab2 Bb2')]
    for j,(key,notes) in enumerate(versions):
        table=dict(zip('C3 D3 E3 F3 G2 A2 B2'.split(),notes.split(),strict=True))
        for q in range(2):
            def score(text):
                return ' '.join(table[n[:2]]+n[2:-1]+str(int(n[-1])//(1+q)) for n in text.split())
            common=dict(BASE,key=key,bpm=([69,65,96,76]if q else [107,91,79,85])[j],meter=('3/2','3/4')[q],
                        instrument='organ'if (j+q)%4==3 else 'harpsichord',florid=[1.,.5,.75,.25][(j+q)%4],
                        school=['santamaria','continuo','couperin','diruta'][(j+q)%4])
            if minor:
                common.update(bpm=([95,128,75,96]if q else [70,83,98,105])[j],style='air',
                              meter='6/8'if q else '3/2',school=['santamaria','couperin','continuo','diruta'][j])
            for i,line in enumerate(('F3*4 A2*2 D3*2 G2*2 C3*2','A2*2 D3*2 G2*2 E3*2 F3*4',
                                     'G2*4 C3*2 F3*2 E3*2 C3*2','C3*2 E3:6*2 F3*2 C3*2 D3*2 G2*2')):
                for name,start in ENDS:
                    seed=(744108 if minor else 327912)+j*1511+q*913+i
                    a=dict(common,text=score(line),finish=score(start),seed=seed,
                           continuation=dict(after=None,keep=len(line.split())))
                    b=dict(common,text=score(start+' C3*2 A2*2 F3*2 D3*2 G2*4 C3*6'),seed=seed+37001)
                    yield f'{name}-{key}-{q}-{i}',a,b

def generate(tag):
    if tag=='transfer':
        for mode in (False,True):
            for n,(name,a,b) in enumerate(reserve(mode)):
                if n%2==int(mode):continue
                def shift(x):
                    return dict(x,seed=x['seed']+89712,style='unspecified',
                                bpm=(49,84,117,130)[(n//2)%4],florid=(.5,.25,1.,.75)[(n//7)%4])
                yield name,shift(a),shift(b)
        return
    if tag in ('reserve','minor'):
        yield from reserve(tag=='minor')
        return
    if tag not in ('case','fresh','later'):raise ValueError(tag)
    if tag=='case':
        request=example()
        for k in range(94885,94889):
            yield 'reported-'+str(k),None,dict(request,seed=k)
        return
    for j in range(8):
        common=dict(BASE,bpm=[76,96,82,71][j%4],instrument='organ' if j==7 else 'harpsichord',
                    florid=[.75,.5,1.,.25][j%4],school=['diruta','couperin','continuo','santamaria'][j%4])
        for i,line in enumerate(LEADS):
            for name,start in ENDS:
                seed=(58910 if tag=='fresh'else 98412)+j*891+i
                a=dict(common,text=line,finish=start,seed=seed,continuation=dict(after=None,keep=len(line.split())))
                b=dict(common,text=start+TAIL,seed=seed+7919)
                yield f'{name}-{j}-{i}',a,b

def inspect(c):
    import reader
    from r029 import join29
    from r029.contact import contact29
    incoming=deepcopy(c['continuation']['after'])
    state=join29.state_of(incoming)
    assert not state['closed']and contact29._valid(state['physical'])
    try:p=reader.chains(**c)
    except ValueError as err:
        reason=str(err)
        return dict(failed=reason[-380:],guide='Incompatible entrance guide'in reason,
                    pair='No compatible entrance grip'in reason,before=incoming['digest'])
    finally:assert incoming==c['continuation']['after']
    proof=verify(p,c)
    trace=p['round024'];j=trace['join29'];body=j['after']['body']
    assert j['before']==incoming['digest'] and j['after']['body']['closed']
    assert j['pause_ms']<=80 and contact29._valid(body['physical'])
    origin=body['starts'][-1]
    ns=[(n['tick']-origin,n['end']-origin,n['pitch'],n['finger'])for n in body['physical']['rows']if n['track']==2]
    got=[]
    if j.get('entry129'):
        if 'early134'not in j:
            assert {entry['mode']for entry in j['refusals']}>=set(('ordinary','near','thin'))
        for x,cut,rank,u,v in j['entry129']:
            assert [1,2,u%12,v%12,rank]in p['counterpoint']['required_motion'] and u-v in (1,2)
            assert p['structure'][1]['event']==p['structure'][2]['event']
            assert p['structure'][1]['voicing'][rank]==u and p['structure'][2]['voicing'][rank]==v
            hold,=[r for r in ns if r[2]==u and r[0]<x and r[1]>=cut]
            step,=[r for r in ns if r[2]==v and r[0]==cut]
            got.append([hold,step])
    timing={}
    if j.get('lead130'):
        lead=j['lead130'];mpb=p['trajectory'][0]['mpb']
        assert 80<lead['required']<=159 and got
        assert any('within 80 ms'in r['reason']for r in j['refusals'])
        assert not j['resolved']and not state['owed']
        for m,t in lead['placed']:
            assert 0<t*mpb<=119*960000 and any(r[0]==t and r[2]==m for r in ns)
        assert any(r['track']==0 and r['tick']==origin for r in body['physical']['rows'])
        timing['timing']=dict(need=lead['required'],first=round(min(n[0] for n in ns if n[0]>=0)*mpb/960000,3),
                              placed=lead['placed'])
    if j.get('early134'):
        before=j['early134']
        assert got and before['missing']and before['was']!=before['now']
        assert all(i==1 for i,_ in before['missing'])
        assert before['width']in (2,3)
        if before['width']==2:assert before['was'][2]==before['now'][2]
        timing['early']=before['width']
    if j.get('evaded138'):
        plan=j['evaded138']
        assert j['mode']=='evaded' and plan['motions']and plan['grip']==list(p['structure'][0]['voicing'])
        upper,last=plan['grip'],state['physical']
        assert upper[-1]-upper[0]==12
        assert {n[0] for n in ns if n[2]==upper[0] and 0<=n[0]<round(960*p['structure'][0]['d'])}
        assert {n[0] for n in ns if n[2]==upper[-1] and 0<=n[0]<round(960*p['structure'][0]['d'])}
        for rank,source,target in plan['motions']:
            assert [rank,target]in j['resolved']and source+1==target==upper[rank]
            assert any(n['track']==2 and n['pitch']==source and n['end']==last['cut']for n in last['rows'])
            assert any(n[0]==0 and n[2]==target for n in ns)
        timing['evaded']=plan
    if j.get('grip137'):
        route=j['grip137']
        assert list(p['structure'][0]['voicing'])==route['grip'] and got
        assert route['grip']not in route['avoided'] and route['index']<min(route['available'],3)
        assert any('within 80 ms' in r['reason'] for r in j['refusals'])
        timing['grip']=route
    if j.get('debt135'):
        assert j['debt135']==state['owed']==j['resolved']and got
        assert 'lead130' not in j
        for rank,key in state['owed']:
            assert p['structure'][0]['voicing'][rank]==key
            assert any(n[0]==0 and n[2]==key for n in ns)
        timing['owed']=j['debt135']
    if j.get('fixed133'):timing['fixed']=True
    if j.get('moving132'):
        assert timing
        for m,was,t in j['moving132']:
            assert was<t and was*mpb<=40*960000 and m in p['structure'][0]['voicing']
            assert any(a==t and pitch==m and (end-a)*mpb>=120*960000 for a,end,pitch,_ in ns)
            phrase=p['voicelines'][0]
            if any(n['m']==m and not n['i'] and n['kind'].startswith('diminution-')
                   and round(n['on']*960)==t for n in p['actions']):
                assert phrase['division_verified']and phrase['keys'][0]==m
                assert phrase['onsets'][0]==phrase['actual_ticks'][0]==t
                assert all(any(n[2]==pitch and n[0]==x for n in ns)
                           for pitch,x in zip(phrase['keys'],phrase['onsets']))
                timing['verified']=len(phrase['onsets'])
        timing['head']=j['moving132']
    assert all(r[-1]is not None for r in p['counterpoint']['required_motion'])
    assert not p['counterpoint']['parallels']and not p['counterpoint']['unprepared']
    return dict(midi=proof['midi'],contacts=proof['contacts'],before=incoming['digest'],after=j['after']['digest'],
                mode=j['mode'],pause=j['pause_ms'],motions=got,joined=len(body['physical']['rows']),**timing)

def preview(p,c):
    import reader,keyaudit
    from r106 import form106
    from r030 import measured30
    from r110 import prefix110
    j=p['round024']['join29']
    if not j.get('preview136'):return {}
    r=j['preview136']
    body=j['after']['body'];hand=body['physical'];limit=hand['cut']
    keep=c['continuation']['keep']
    assert r['was']!=r['now'] and p['structure'][r['first']]['event']==keep
    assert limit==round(p['bass'][keep][1]*960)
    assert all(n['tick']<limit and n['end']<=limit for n in hand['rows'])
    assert body['starts']==[0]and body['stages']==1 and not body['closed']
    assert len(body['history30'])==min(keep,measured30.WINDOW)
    assert body['last']['b']==p['bass'][keep-1][0]
    assert all(g['stop']<=keep for g in p['round024']['variation106'])
    assert body['form106']['past']==[form106.describe(p,0,keep)]
    if 'pulse110'in body:
        period,width=prefix110.size(p['time_signature'])
        assert len(body['pulse110']['words'])==min(limit//width,period*prefix110.BAR_LIMIT)
    notes,_,_=keyaudit.decode(reader.verified29(p))
    for start,end,rank,x,y in r['preview']:
        assert limit<start<end and x-y in (1,2)
        assert any(t<start and u>=end and m==x and h==2 for t,u,m,h in notes)
        assert any(t==end and m==y and h==2 for t,u,m,h in notes)
    return dict(forecast=dict(keep=keep,cut=limit,notes=len(hand['rows']),motions=r['preview']))

def cases(v,tag):
    spec=run.init(v)
    import reader
    out={};tot=Counter()
    for ident,a,b in generate(tag):
        if a:
            try:prior=reader.chains(**a)
            except ValueError as err:out[ident]=dict(prior=str(err)[:80]);continue
            verify(prior,a)
            b=dict(b,continuation=dict(after=prior['round024']['join29']['after'],keep=None))
        row=out[ident]=inspect(b)
        if a:row.update(preview(prior,a))
        tot.update(calls=1,won='midi'in row,scope=bool(row.get('motions')))
        if len(out)%20==0:print(v,tag,tot,flush=True)
    print(v,tag,tot,flush=True)
    if tag=='case':
        # No modified predecessor can get as far as the entrance planner.
        fake=example()
        fake['continuation']['after']['body']['physical']['rows'][0]['pitch']+=1
        try:reader.chains(**fake)
        except ValueError:pass
        else:raise AssertionError('modified hand accepted')
    run.write(L/f'{v}-{tag}.json.gz',dict(source=spec['after_sha256'],jobs=out))
if __name__=='__main__':cases(*sys.argv[1:])
