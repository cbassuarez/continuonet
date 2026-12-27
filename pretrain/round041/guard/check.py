"""One-process R041 replay with pre-existing requests only."""
from collections import Counter
from contextlib import contextmanager
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import json,sys,os

for name in ('VECLIB_MAXIMUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','OMP_NUM_THREADS'):
    os.environ[name]='1'
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
LOCAL=ROOT/'local/round041/guard'
sys.path.insert(0,str(ROOT/'pretrain/round040/guard'))
import guard as prior
PINS={
 'pretrain/round040/transfer/panel.json':'d1d99753ce5e131353ea96f828b742ea571babd0533f10b7a8990ad28310d90e',
 'local/round040/transfer/player-4229d35dfbfe.json':'209565cc4c3c3e0e1d0e5ca04b4835c61c52f458019d3afabbec56505b1a6da7',
 'local/round040/transfer/player-bde17aab1ec4.json':'d0d38529750bad9853a3b27e178c2aee9e8049e278fbfcb8e86a80f993bf3e0f',
 'local/round040/installed.json':'8139ecf45b1c957d3fb63e1137bb059f7c16d54a3388805d876af8da4568a019',
 'local/round040/intent/index.json':prior.PIN}
RANK=((38,40),(38,44),(39,95))
NEW=[(40,i) for i in (7,17,18,21,85)]
TARGETS=[*RANK,*NEW]
CONTROL=(38,16)
UNIT=960000


def sha(data):return sha256(data).hexdigest()


def enter(path):
    assert __debug__ and sys.dont_write_bytecode
    package=Path(path).resolve()
    manifest=json.loads((package/'r041/manifest.json').read_bytes())
    assert sha(json.dumps(manifest['files'],sort_keys=True).encode())==manifest['sha256']
    for name,pin in manifest['files'].items():
        assert sha((package/name).read_bytes())==pin
    archive=sha(package.with_suffix('.zip').read_bytes())
    sys.path.insert(0,str(package))
    os.chdir(package)
    import reader
    assert Path(reader.__file__).parent==package
    return archive


def load_data(path):
    raw=(ROOT/path).read_bytes()
    assert sha(raw)==PINS[path]
    return json.loads(raw)


def requests():
    panel,a,b,old,ix=map(load_data,PINS)
    book={}
    for group,i in NEW:
        early,r40=a['results'][i],b['results'][i]
        assert early['index']==i==r40['index']
        assert early['midi']==r40['return_trace']['ordinary']
        book[group,i]=dict(cfg=panel[i]['cfg'],prior=early['midi'],r40=r40['midi'],
                           raw=early['notes'],clock=early['clock'],assignments=early['assignments'])
    index={(int(r['panel'][5:]),r['index']):r for r in ix['results']}
    import keyaudit
    for k in (*RANK,CONTROL):
        snap=prior.read(index,k)
        r40,=[r for r in old if (int(r['panel'][5:]),r['index'])==k]
        assert sha(snap['final_midi'])==r40['reference']
        keys,tempo,ppq=keyaudit.decode(snap['final_midi'])
        book[k]=dict(cfg=snap['cfg'],prior=r40['reference'],r40=r40['midi'],
                     raw=keys,clock=tempo,assignments=snap['final']['fingering']['assignments'])
    return book


def verify(p):
    import reader,keyaudit,legacy06,substitution15,mr09
    from r029 import join29
    data=reader.verified41(p)
    assert reader.verified40(p)==data==legacy06.encode(p)
    assert p['round024']['model']=='R041'
    raw=keyaudit.decode(data)
    assert raw[2]==960 and keyaudit.scan(*raw)['passed']
    assert mr09.verify(p,raw)==p['mr09']['joined']
    assert substitution15.verify(*raw,p['fingering']['assignments'])
    join29.complete(p,join29.sevenths(p,None),p['fingering']['assignments'])
    return raw


def call(d,**options):
    import reader
    cfg=dict(d['cfg'],**options)
    frozen=deepcopy(cfg)
    prior.reset()
    try:
        p=reader.chains(**cfg)
    finally:
        prior.reset()
        assert frozen==cfg
    verify(p)
    return p


def sign_predictions(archive,descriptors,mode):
    import numpy as np
    return np.round([archive.predict('signs',item,mode) for item in descriptors],6).tolist()


@contextmanager
def watch():
    """Capture the actual argument to Archive.add and the next predictor call's inputs."""
    import voice20
    watches={}
    records=[]
    prepare,segment=voice20.Player.prepare,voice20.Player.segment
    def hear(player,i,*args):
        from r040.return40 import _gesture
        proposal=_gesture.get()
        if proposal is None or proposal[0].slot!=i:
            return segment(player,i,*args)
        state=deepcopy(player.written20)
        native=player.written20.add
        observed=[]
        def remember(item,value):
            observed.append((item,value))
            return native(item,value)
        with patch.object(player.written20,'add',remember):
            result=segment(player,i,*args)
        row=player.log[-1]
        if row.get('heard41'):
            (item,value),=observed
            rank,=[r for r,x in enumerate(player.descriptors) if x is item]
            watches[id(player)]=(i,deepcopy(row['heard41']),deepcopy(row['strikes']),rank,value,state,
                                 deepcopy(player.descriptors),list(player.past20.events))
        return result
    def step(player,i,*args):
        result=prepare(player,i,*args)
        old=watches.get(id(player))
        if old and old[0]+1==i:
            j,heard,strikes,rank,family,state,descriptors,events=watches.pop(id(player))
            row=player.log[-1]
            def rival(r=rank,label=family):
                a=deepcopy(state)
                a.add(descriptors[r],label)
                return sign_predictions(a,player.descriptors,player.placement)
            direct=rival()
            stored=row['choice20']['signs']
            assert direct==stored
            earlier=heard['earlier']
            records.append(dict(slot=j,heard=heard,strikes=strikes,rank=rank,family=family,
                   activity=events[-1],signs=stored,
                   wrong_family=rival(label=0)!=stored,
                   earlier_pair=rival(earlier['voice'],earlier['family'])!=stored,
                   other_rank=[rival(r)!=stored for r in range(3) if r!=rank]))
        return result
    with patch.object(voice20.Player,'segment',hear),patch.object(voice20.Player,'prepare',step):
        yield records
    assert segment is voice20.Player.segment and prepare is voice20.Player.prepare


def audit(k,d,p,records):
    import reader
    keys,tempo,ppq=verify(p)
    tr=p['round024']
    assert 'answer38' not in tr
    log=tr['return40']
    assert d['prior']==log['reference']!=tr['sha256']
    route=log['route']
    j=route['slot']
    s=p['structure'][j]
    lo,hi=[round(ppq*t) for t in (s['t'],s['t']+s['d'])]
    assert list(map(tuple,d['clock']))==tempo
    old=list(map(tuple,d['raw']))
    def prefix(keys):return [n for n in keys if n[0]<lo or n[3]!=2]
    def fingers(records):return {prior.key(n):n for n in records}
    assert prefix(old)==prefix(keys)
    former=fingers(d['assignments'])
    current=fingers(p['fingering']['assignments'])
    assert all(current[n]==former[n] for n in prefix(old))
    early=lo+(hi-lo)//5
    chord=[n for n in old if n[0]<=early<n[1] and n[3]==2]
    grip=tuple(sorted(n[2] for n in chord))
    assert grip==tuple(s['voicing'])
    held,=[n for n in chord if n[0]<lo]
    bass,=[n for n in old if n[0]==lo and not n[3] and n[2]==s['b']]
    assert held[2]%12==s['b']%12
    host,=[n for n in chord if n not in current]
    support,=[n for n in chord if n!=held and n!=host]
    assert support in current and current[support]==former[support]
    assert host[0]>=lo and support[0]>=lo
    notes=[(x,y,m) for x,y,m,u in keys if lo<=x<hi and u==2 and (x,y,m,u)!=support]
    assert len(notes)>=3 and notes==list(route['notes'])
    assert notes[0][0]==host[0] and notes[-1][1]==host[1]
    assert notes[0][2]==notes[-1][2]==host[2]
    assert all(x<y<=u<v and abs(m-n) in (1,2) for (x,y,m),(u,v,n) in zip(notes,notes[1:]))
    assert notes[-1][0]<min(n[1] for n in (bass,held,support))
    assert all(not lo<t<hi for t,q in tempo)
    rate=next(q for t,q in reversed(tempo) if t<=lo)
    joint=max(host[0],support[0])
    together=(notes[0][1]-joint)*rate
    last=(host[1]-notes[-1][0])*rate
    assert together>=150*UNIT and last>=100*UNIT and notes[0][1]>early
    src=route['original']
    def translation(ceil):
        def delta(t):
            whole,part=divmod(t*UNIT,rate)
            return whole+(int(part>0) if ceil else int(part*2>rate or part*2==rate and whole%2==1))
        low=max(early+1,joint+delta(150))-src[0][2]
        high=min(host[1]-delta(100),min(n[1] for n in (bass,held,support))-1)-src[-1][1]
        assert low<=high
        return max(low,min(0,high))
    shift=translation(True)
    assert shift==route['shift'] and abs(shift)*4<=hi-lo
    for off,((a,b,m),(z,x,y)) in enumerate(zip(notes,src,strict=True)):
        assert m-host[2]==z-src[0][0]
        assert (not off or a==x+shift) and (off+1==len(notes) or b==y+shift)
    rank=grip.index(host[2])
    steps=[0]
    for (_,_,a),(_,_,b) in zip(notes,notes[1:]):steps.append(steps[-1]+(1 if b>a else -1))
    assert steps[-1]==0
    shape=('upper' if steps[1]>0 else 'lower') if len(steps)==3 else (
        'trill' if steps[2:4]==steps[:2] else 'turn' if min(steps)<0<max(steps) else 'line')
    family=2 if len(steps)==3 else 1 if shape=='trill' else 3
    assert (rank,steps)==(route['rank'],route['steps'])
    line=p['voicelines'][j]
    observed=line['heard41']
    assert all(observed[name]==v for name,v in dict(rank=rank,family=family,shape=shape,steps=steps).items())
    heard=line['heard20']
    assert (heard['voice'],heard['family'],heard['activity'],heard['attacks'])==(rank,family,2,len(steps)+1)
    assert list(line['strikes'][rank])==[(m,x,y) for x,y,m in notes]
    assert [i for i,row in enumerate(p['voicelines']) if 'heard41' in row]==[j]
    ledger=reader.performance(p)
    decoded={(a['start'],a['stop'],a['pitch'],a['track']):a for a in ledger['contacts']}
    assert sorted(decoded)==keys
    assert all(decoded[x,y,m,2]['line']['voices']==['v'+str(rank)] for x,y,m in notes)
    decoded[(*notes[0],2)]['line']['voices']=[]
    assert reader.performance(p)!=ledger
    hits=[v for v in records if v['slot']==j and v['heard']==observed and v['strikes']==line['strikes']
          and v['signs']==p['voicelines'][j+1]['choice20']['signs']]
    assert hits
    assert all((v['rank'],v['family'],v['activity'])==(rank,family,2) for v in hits)
    old_label=observed['earlier']
    if k in RANK:assert old_label['voice']!=rank
    v=hits[0]
    return dict(panel=k[0],index=k[1],slot=j,rank=rank,family=family,shape=shape,earlier=old_label,
                next_earlier=v['earlier_pair'],next_rank_only=any(v['other_rank']),next_plain=v['wrong_family'],
                shift=shift,nearest=translation(False),joint_ms=round(together/UNIT,5),
                final_ms=round(last/UNIT,5),midi=tr['sha256'],same_R040=d['r40']==tr['sha256'])


def mutations(p):
    import reader
    cases=['empty_list','empty_dict','rank','family','steps','earlier','measured_rank',
           'measured_family','signs','strikes','fingers','route','evidence','ledger_movement']
    for name in cases:
        q=deepcopy(p)
        tr=q['round024']
        route=tr['return40']['route']
        j=route['slot']
        row=q['voicelines'][j]
        h=row['heard41']
        if name=='empty_list':q['trajectory']=[]
        elif name=='empty_dict':q['trajectory']={}
        elif name=='rank':h['rank']+=1
        elif name=='family':h['family']=0
        elif name=='steps':h['steps'][1]*=-1
        elif name=='earlier':h['earlier']['family']+=1
        elif name=='measured_rank':row['heard20']['voice']+=1
        elif name=='measured_family':row['heard20']['family']=0
        elif name=='signs':q['voicelines'][j+1]['choice20']['signs'][0][0]+=.01
        elif name=='strikes':row['strikes']=[]
        elif name=='fingers':q['fingering']['assignments'][0]['finger']=0
        elif name=='route':route['shift']+=1
        elif name=='evidence':tr['evidence']=''
        elif name=='ledger_movement':
            assert tr['movement']
            tr['movement']=[]
        else:raise AssertionError(name)
        for fn in (reader.verified41,reader.performance):
            try:fn(q)
            except ValueError as exc:assert str(exc)=='Performance or evidence changed after verification'
            else:raise AssertionError('accepted '+name)
    reader.verified41(p)
    return cases


def fallback(d):
    """Split one observed part across two tracks. Do not change the keys."""
    from r041 import listen41
    import reader
    native=listen41.heard
    trials=Counter()
    def conflict(row,keys,grip,a,b):
        actual=native(row,keys,grip,a,b)
        if actual is None:return None
        trials['clear']+=1
        tracks=[list(r) for r in row['strikes']]
        index=actual['rank']
        support,=[j for j,part in enumerate(tracks) if len(part)==1]
        # Preserve every original MIDI attack, but give both voices more than one.
        tracks[support].append(tracks[index].pop(1))
        assert Counter(tuple(n) for r in tracks for n in r)==Counter(tuple(n) for r in row['strikes'] for n in r)
        changed=native(dict(row,strikes=tracks),keys,grip,a,b)
        assert changed is None
        trials['ambiguous']+=1
        for name,mutated in [('not_return',dict(row,type='line')),('no_strikes',dict(row,strikes=[]))]:
            assert native(mutated,keys,grip,a,b) is None
            trials[name]+=1
        assert native(row,[],grip,a,b) is None
        trials['missing_attacks']+=1
        return changed
    with patch.object(listen41,'heard',conflict):
        p=call(d)
    assert native is listen41.heard and trials['clear']>0
    assert 'return40' not in p['round024']
    assert not any('heard41' in line for line in p['voicelines'])
    assert sha(reader.verified41(p))==d['prior']
    assert p['fingering']['assignments']==d['assignments']
    return dict(midi=d['prior'],internal_calls=trials)


def main(path):
    seal=enter(path)
    data=requests()
    import reader
    from r024.ledger24 import fingerprint
    rows=[]
    saved={}
    bad=Counter()
    for k in TARGETS:
        d=data[k]
        with watch() as w:p=call(d)
        result=audit(k,d,p,w)
        bad.update(mutations(p))
        saved[k]=p
        rows.append(result)
        print(k,result['rank'],result['family'],result['shift'],result['joint_ms'],result['final_ms'],flush=True)
    trial=fallback(data[RANK[0]])
    print('fallback',trial,flush=True)
    repeated=[]
    def repeat(k):
        old=saved[k]
        p=call(data[k])
        assert reader.verified41(old)==reader.verified41(p)
        assert old['round024']['evidence']==p['round024']['evidence']
        assert fingerprint(old['voicelines'])==fingerprint(p['voicelines'])
        repeated.append(k)
        print('repeat',k,flush=True)
    repeat(RANK[0])
    explicit=[]
    for slot in (5,0):
        p=call(data[CONTROL],answer=slot)
        trace=p['round024']
        assert 'return40' not in trace and not any('heard41' in w for w in p['voicelines'])
        assert trace['answer38']['reference']==data[CONTROL]['prior']
        assert trace['answer38']['status']==('played' if slot==5 else 'declined')
        if slot==5:assert trace['sha256']=='aac070d4aad53cc41aedcb80684f3a2ef1825773555aa2a850744f69784d1fe2'
        else:assert trace['sha256']==data[CONTROL]['prior']
        explicit.append(dict(slot=slot,midi=trace['sha256'],status=trace['answer38']['status']))
    try:call(data[RANK[0]],answer='restore',instrument='unavailable')
    except ValueError as exc:assert str(exc)=='Unknown instrument'
    else:raise AssertionError('invalid request')
    for k in [RANK[1],NEW[0],NEW[-1],RANK[0]]:repeat(k)
    for p in saved.values():reader.verified41(p)
    prior.reset()
    results=dict(archive=seal,script=sha(Path(__file__).read_bytes()),guard=sha(Path(prior.__file__).read_bytes()),
                 pins=PINS,records=rows,tamper=bad,fallback=trial,explicit=explicit,invalid_rejected=True,
                 repeated=repeated)
    (HERE/'results.json').write_text(json.dumps(results,indent=1,default=lambda v:v.item())+'\n')
    print('passed',len(rows),sum(bad.values()),len(repeated))


if __name__=='__main__':main(sys.argv[1])
