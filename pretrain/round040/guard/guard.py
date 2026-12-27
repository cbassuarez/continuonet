"""Verify isolated real reader calls on exposed requests only."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import gzip,json,os,pickle,sys
for env in ('MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','VECLIB_MAXIMUM_THREADS'):
    os.environ[env]='1'
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
DATA=ROOT/'local/round040/intent'
LOCAL=ROOT/'local/round040/guard'
PIN='ca610b19d9f278d0e9ebf1a61ae56d4e204d6fb264e271aed0642811dca2854c'
KNOWN=[(28,i) for i in (21,28,35,40,53)]+[(38,i) for i in (0,16,17,21,40)]
DISCOVERED=[(35,48)]


def sha(raw):return sha256(raw).hexdigest()


def enter(path):
    assert __debug__ and sys.dont_write_bytecode
    player=Path(path).resolve()
    seal=json.loads((player/'r040/manifest.json').read_bytes())
    assert player.name=='player-'+seal['sha256'][:12]
    for name,digest in seal['files'].items():
        assert sha((player/name).read_bytes())==digest
    os.chdir(player)
    sys.path.insert(0,str(player))
    import reader
    assert Path(reader.__file__).parent==player
    data=(DATA/'index.json').read_bytes()
    assert sha(data)==PIN
    index=json.loads(data)['results']
    assert len(index)==384
    return seal['sha256'],{(int(row['panel'][5:]),row['index']):row for row in index}


def read(index,k):
    r=index[k]
    path=DATA/f'round{k[0]:03}-{k[1]:02}.pkl.gz'
    binary=path.read_bytes()
    assert sha(binary)==r['digest']
    data=pickle.loads(gzip.decompress(binary))
    assert (data['panel'],data['index'])==(r['panel'],r['index'])
    return data


def reset():
    from r030 import measured30
    from r031 import commit31
    from r036 import prepare36
    from r038 import answer38
    from r040 import return40
    assert measured30._active.get() is None and commit31._window.get()==(None,None)
    assert prepare36._stream.get() is False and answer38._RESTORE.get() is None
    assert return40._gesture.get() is None


def ticks(a):return round(a['on']*960),round(a['end']*960)
def key(a):return a['tick'],a['end'],a['pitch'],a['track']


def route_checks(d,r):
    import keyaudit
    source=d['source']
    before=d['final']
    i=r['slot']
    s=before['structure'][i]
    start,end=[round(x*960) for x in (s['t'],s['t']+s['d'])]
    early=start+(end-start)//5
    assert 0<i<len(before['structure'])-1 and i not in before['round024']['omit']
    assert i-1 in before['round024']['ground28']['held']
    assert s['b']==source['structure'][i]['b'] and s['degrees']==source['structure'][i]['degrees']
    old=source['structure'][i]['voicing'][r['source_rank']]
    home=s['voicing'][r['rank']]
    assert old%12==home%12==s['degrees'][r['role']] and r['role'] in (3,5)
    part=list(source['voicelines'][i]['strikes'][r['source_rank']])
    assert part==list(r['original'])
    assert len(part)>=3 and part[0][0]==part[-1][0]==old
    assert all(1<=abs(x-y)<=2 and a<b<=c<e for (x,a,b),(y,c,e) in zip(part,part[1:]))
    source_notes=set(keyaudit.decode(d['source_midi'])[0])
    assert all((a,b,k,2) in source_notes for k,a,b in part)
    keys,tempo,ppq=keyaudit.decode(d['final_midi'])
    active=[n for n in keys if n[-1]==2 and n[0]<=early<n[1]]
    assert sorted(n[2] for n in active)==list(s['voicing'])
    kept,=[n for n in active if n[0]<start]
    assert kept[2]%12==s['b']%12
    fresh=[n for n in active if n[0]>=start]
    assert len(fresh)==2
    host,=[n for n in fresh if n[2]==home]
    other,=[n for n in fresh if n[2]!=home]
    bass,=[n for n in keys if n[-1]==0 and n[2]==s['b'] and n[0]==start]
    third=(s['degrees'][3]-s['b'])%12
    assert third in (3,4) and {(n[2]-s['b'])%12 for n in fresh}=={third,7}
    shift=r['shift']
    assert abs(shift)*4<=end-start
    expected=[(a+shift if j else host[0],b+shift if j+1<len(part) else host[1],m+home-old)
              for j,(m,a,b) in enumerate(part)]
    assert expected==r['notes']
    assert all((m-s['b'])%12!=7-third for a,b,m in expected)
    assert [m for a,b,m in expected if m!=home and m%12 in s['pcs']]==[]
    assert expected[0][1]>early and min(other[1],bass[1],kept[1])>expected[-1][0]
    clock=keyaudit.clock(tempo)
    ms=lambda a,b:(clock(b)-clock(a))/960000
    assert ms(max(n[0] for n in fresh),expected[0][1])>=149
    assert ms(expected[-1][0],host[1])>=99
    assert all(x<y for x,y,z in expected)
    return host,other,kept,bass


def survey(index):
    import assess10
    from r024.ledger24 import fingerprint
    from r040 import return40
    from r029 import join29
    count=Counter()
    offers={}
    for k in index:
        d=read(index,k)
        p=d['final']
        # R039 binds the original evidence fields. R040 adds mr09 and cadence_pairs.
        keys=('key','instrument','seed','meter','time_signature','expanded','bass','fingering',
              'structure','actions','registration','voicelines','cadential','counterpoint',
              'events','temperament','mr06','trajectory')
        prior={field:value for field,value in p['round024'].items() if field!='evidence'}
        assert p['round024']['evidence']==fingerprint(dict({a:p.get(a) for a in keys},trace=prior))
        assert assess10.encode(p)==d['final_midi']
        assert assess10.encode(d['source'])==d['source_midi']
        trace=p['round024']
        assert sha(d['source_midi'])==trace['ground28']['source']==index[k]['source']
        assert trace['sha256']==index[k]['final']==sha(d['final_midi'])
        if not trace['ground28']['selected']:
            count['not_selected']+=1
            continue
        if 'hand28' in trace:
            count['hand28']+=1
            continue
        join29.complete(p,join29.sevenths(p,None),p['fingering']['assignments'])
        options=return40.proposals(d['source'],p,[])
        count['offer' if options else 'none']+=1
        if not options:continue
        offers[k]=[r for g,r in options]
        for g,r in options:
            route_checks(d,r)
            count['checked']+=1
    return count,offers


def verified(p):
    import reader,keyaudit,substitution15,legacy06,mr09
    raw=reader.verified40(p)
    notes,tempo,ppq=decoded=keyaudit.decode(raw)
    assert p['round024']['model']=='R040'
    assert ppq==960 and keyaudit.scan(*decoded)['passed']
    assert sorted(key(r) for r in p['fingering']['assignments'])==notes
    assert substitution15.verify(*decoded,p['fingering']['assignments'])
    assert legacy06.encode(p)==raw
    assert mr09.verify(p,decoded)==p['mr09']['joined']
    assert sorted((*ticks(a),a['m'],0 if a['bass'] else 1 if a['hand']=='L' else 2)
                  for a in p['actions'])==notes
    return decoded


def changed(d,p,raw,offers):
    import reader,keyaudit
    from r029 import join29
    prev=d['final']
    tr=p['round024']
    log=tr['return40']
    r=log['route']
    assert log['reference']==sha(d['final_midi'])!=tr['sha256']
    assert any(all(r[k]==v for k,v in u.items()) for u in offers)
    host,other,kept,bass=route_checks(d,r)
    i=r['slot']
    t=round(960*p['structure'][i]['t'])
    assert 'answer38' not in tr
    for k in ('structure','counterpoint','cadential','registration','key','seed','meter','bass','instrument'):
        assert prev[k]==p[k],k
    assert raw[1:]==keyaudit.decode(d['final_midi'])[1:]
    def prior(w):
        return ([a for a in w['actions'] if a['hand']=='L' or ticks(a)[0]<t],
                {key(f):f for f in w['fingering']['assignments'] if f['track']!=2 or f['tick']<t})
    assert prior(prev)==prior(p)
    old={key(f):f for f in prev['fingering']['assignments']}
    current={key(f):f for f in p['fingering']['assignments']}
    assert all(current[k]==old[k] for k in (other,kept,bass))
    assert r['previous']==old[host]['finger']
    finger=[]
    for a,b,m in r['notes']:
        f=current[a,b,m,2]
        assert 'transfer' not in f
        finger.append(f['finger'])
    assert finger==r['fingers'] and [v-finger[0] for v in finger]==r['steps']
    assert all(y-x==(1 if m2>m else -1) for x,y,(_,_,m),(_,_,m2) in
               zip(finger,finger[1:],r['notes'],r['notes'][1:]))
    line=p['voicelines'][i]
    assert line['type']=='return40' and line['heard20']['activity']
    assert line['heard20']['attacks']==len(finger)+1
    assert list(line['strikes'][r['rank']])==[(m,a,b) for a,b,m in r['notes']]
    assert [k for k,w in enumerate(p['voicelines']) if w.get('type')=='return40']==[i]
    contacts=reader.performance(p)['contacts']
    ledger={(c['start'],c['stop'],c['pitch'],c['track']):c for c in contacts}
    assert sorted(ledger)==raw[0]
    assert all(ledger[(*n,2)]['line']['voices']==['v'+str(r['rank'])] for n in r['notes'])
    join29.complete(p,join29.sevenths(p,None),p['fingering']['assignments'])
    return dict(slot=i,length=len(finger),shift=r['shift'],role=r['role'],
                refused=len(log['refusals']),later=r['later_ms'],midi=tr['sha256'],evidence=tr['evidence'])


def tamper(p):
    import reader
    slot=p['round024']['return40']['route']['slot']
    cases=['reference','route','original','steps','fingers','shift','refusals','omitted','heard',
           'strikes','evidence','assignment','action','mr09','cadence_pairs','trajectory','temperament']
    for name in cases:
        q=deepcopy(p)
        tr=q['round024']
        new=tr['return40']
        r=new['route']
        if name=='reference':new['reference']='0'*64
        elif name=='route':new.pop('route')
        elif name=='original':r['original']=r['original'][:-1]
        elif name=='steps':r['steps'][1]*=-1
        elif name=='fingers':r['fingers'][0]+=1
        elif name=='shift':r['shift']+=1
        elif name=='refusals':new['refusals'].append(dict(reason='spurious'))
        elif name=='omitted':tr['omit']=list(tr['omit'])+[slot]
        elif name=='heard':q['voicelines'][slot]['heard20']['attacks']+=1
        elif name=='strikes':q['voicelines'][slot]['strikes']=[]
        elif name=='evidence':tr['evidence']='0'*64
        elif name=='assignment':
            next(n for n in q['fingering']['assignments'] if key(n)==(*r['notes'][0],2))['finger']=0
        elif name=='action':
            next(a for a in q['actions'] if a['i']==slot and a['hand']=='R')['m']+=1
        elif name=='trajectory':q['trajectory'][0]['mpb']+=1
        elif name in ('mr09','cadence_pairs','temperament'):
            assert q[name]
            q[name]={}
        else:raise AssertionError
        try:reader.verified40(q)
        except ValueError as exc:
            assert str(exc)=='Performance or evidence changed after verification',exc
        else:raise AssertionError('accepted '+name)
        reset()
    assert reader.verified40(p)
    return cases


def run(path):
    seal,index=enter(path)
    import reader
    from r040 import return40
    from r024.ledger24 import fingerprint
    census,offers=survey(index)
    print('survey',census,flush=True)
    ids=KNOWN+DISCOVERED+[(28,2),(35,0),(38,4),(39,14)]
    records={}
    saved={}
    tested=Counter()
    def call(k,**kw):
        d=read(index,k)
        cfg=dict(d['cfg'],**kw)
        frozen=deepcopy(cfg)
        reset()
        try:p=reader.chains(**cfg)
        finally:
            reset()
            assert frozen==cfg
        verified(p)
        return d,p
    def same(d,p):
        a=d['final']
        assert d['final_midi']==reader.verified40(p)
        for key in ('actions','structure','fingering','voicelines','trajectory','temperament','mr09','cadence_pairs'):
            assert fingerprint(a[key])==fingerprint(p[key]),key
    def plain(k,again=False):
        d,p=call(k)
        tr=p['round024']
        assert 'answer38' not in tr and ('return40' in tr)==(k in KNOWN+DISCOVERED),k
        if k in KNOWN+DISCOVERED:
            result=changed(d,p,verified(p),offers[k])
            if not again:tested.update(tamper(p))
        else:
            same(d,p)
            result=dict(midi=tr['sha256'],evidence=tr['evidence'])
        if again:
            assert records[str(k)]==result
            assert reader.verified40(p)==reader.verified40(saved[k])
            assert fingerprint(saved[k]['round024'])==fingerprint(tr)
        else:
            records[str(k)]=result
            saved[k]=p
        print('repeat' if again else 'ordinary',k,result.get('slot'),flush=True)
    for k in ids:plain(k)
    target=KNOWN[0]
    results=dict(archive=seal,pin=PIN,survey=census,records=records,tamper=tested)
    LOCAL.mkdir(exist_ok=True,parents=True)
    (LOCAL/'observed.json').write_text(json.dumps(results,indent=1))
    return results,call,same,plain,target,saved


def isolation(path):
    result,call,same,plain,first,saved=run(path)
    import reader
    from r040 import return40
    other=(38,16)
    checks=[]
    for k,answer in [(first,7),(other,5),(first,'restore'),(first,0)]:
        d,p=call(k,answer=answer)
        tr=p['round024']
        old=tr['answer38']
        assert 'return40' not in tr and old['requested']==answer
        assert old['reference']==sha(d['final_midi']) and tr['sha256']==old['sha256']
        assert not any(n.get('type')=='return40' for n in p['voicelines'])
        if old['status']=='declined':same(d,p)
        else:assert old['status']=='played' and tr['sha256']!=old['reference']
        if answer==0:assert old['status']=='declined'
        checks.append(dict(panel=k[0],index=k[1],answer=answer,status=old['status'],midi=tr['sha256']))
        print('answer',k,answer,old['status'],flush=True)
    assert any(row['status']=='played' for row in checks)
    result['explicit']=checks
    plain(first,again=True)
    for options in (dict(continuation={}),dict(study={'mode':'cadence'})):
        d,p=call(first,**options)
        tr=p['round024']
        assert not {'answer38','return40'}.intersection(tr)
        assert not any(w.get('type')=='return40' for w in p['voicelines'])
        assert ('join29' in tr)==('continuation' in options)
        result[next(iter(options))]=tr['sha256']
    for options in (dict(answer=True),dict(answer=7,study={'mode':'cadence'}),
                    dict(answer='restore',instrument='not-an-instrument'),
                    dict(continuation={},instrument='not-an-instrument')):
        try:call(first,**options)
        except ValueError:pass
        else:raise AssertionError('bad request accepted')
    result['invalid_requests']=4
    project=return40.project
    declined=[]
    def reject(player,i,events):
        active=return40._gesture.get()
        if active is not None and i==active[0].slot:
            declined.append(i)
            raise return40.Decline('isolated guard test')
        return project(player,i,events)
    with patch.object(return40,'project',reject):
        d,p=call(first)
        same(d,p)
        assert 'return40' not in p['round024'] and declined
    result['injected_refusal']=declined
    assert return40.project is project
    plain(other,again=True)
    class Interrupted(Exception):pass
    def abort(player,i,events):
        if return40._gesture.get() is not None:raise Interrupted
        return project(player,i,events)
    with patch.object(return40,'project',abort):
        try:call(other)
        except Interrupted:pass
        else:raise AssertionError('no invitation')
    result['interrupted']=True
    assert return40.project is project
    for k in [first,(28,28),(28,40),(38,17),other,first]:
        plain(k,again=True)
    result['replayed']=8
    for p in saved.values():reader.verified40(p)
    reset()
    result['script']=sha(Path(__file__).read_bytes())
    (HERE/'results.json').write_text(json.dumps(result,indent=1)+'\n')
    print('passed',len(saved),sum(result['tamper'].values()),result['replayed'])


if __name__=='__main__':
    isolation(sys.argv[1])
