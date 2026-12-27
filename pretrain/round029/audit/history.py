"""Small-block and malformed-history checks, independent of the main two-part audit.

Run .venv/bin/python -IB pretrain/round029/audit/history.py PATH_TO_SEALED_PLAYER
An original-development run may report schema defects. The command saves the
complete result before exiting nonzero if malformed states are admitted.
"""
from pathlib import Path
from copy import deepcopy
import json,sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import capture as c
PLAYER,_=c.load()
import keyaudit,reader,substitution15
Q=960
MS=960000


def scores():
    out={}
    for name,pitches,bpm in [('steps',('C3','D3'),106),('fifth',('C3','G2'),86),
                             ('sixth',('C3','A2'),106)]:
        jobs=[]
        for i in range(6):
            x,y=pitches[i%2],pitches[(i+1)%2]
            text=f'{x}*0.5 {y}*0.5 F2 | G2 C3'
            jobs.append((dict(key='C',text=text,meter='2/4',bpm=bpm,timing='micro',
                              florid=0,seed=293100+i),1 if i<5 else None))
        out[name]=jobs
    # Pilot selection, then fixed for the next archive. The descent has a
    # real exchange followed by two promised destinations at the cut.
    first=c.samples()[14]['first']
    assert first['seed']==284715
    short=dict(key='C',meter='2/4',bpm=113,timing='micro',
               instrument=first['instrument'],florid=0,text='C3 C3 | F2 G2 | C3*2')
    out['exchange']=[(first,12)]+[(dict(short,seed=293000+i),1 if i<5 else None) for i in range(6)]
    return out


def identity(r):
    return r['tick'],r['end'],r['pitch'],r['track']


def move(r,d):
    x=dict(r,tick=r['tick']+d,end=r['end']+d)
    if 'transfer' in r:
        tr=r['transfer']
        x['transfer']=dict(tr,start=tr['start']+d,end=tr['end']+d)
    return x


def absolute(rows,clock,origin=0):
    def stamp(r):
        tr=r.get('transfer')
        return (clock(r['tick'])+origin,clock(r['end'])+origin,r['pitch'],r['track'],r['finger'],r['hand'],
                (clock(tr['start'])+origin,clock(tr['end'])+origin,tuple(tr['fingers'])) if tr else ())
    return sorted(stamp(r) for r in rows)


def audit(rows,t):
    raw=sorted(map(identity,rows)),t,Q
    assert keyaudit.scan(*raw)['passed']
    assert substitution15.verify(*raw,rows)


def chain(jobs):
    # Separately assembled full history uses two ticks per ms of added wait.
    # No timeline ever comes from a direct call to the joining algorithm.
    stages=[]
    tokens=[]
    rows=[]
    tempos=[]
    elapsed=cursor=0
    starts=[]
    absolute_rows=[]
    for index,(cfg,keep) in enumerate(jobs):
        token=json.loads(json.dumps(tokens[-1])) if tokens else None
        try:
            p=reader.chains(**cfg,continuation=dict(after=token,keep=keep))
        except reader.NoReading as exc:
            return dict(stages=stages,declined=index,why=str(exc)[:220]),tokens
        assert token==(tokens[-1] if tokens else None)
        data=reader.verified29(p)
        notes,tempo,ppq=keyaudit.decode(data)
        assert ppq==Q and p['seed']==cfg['seed']
        info=p['round024']['join29']
        assert info['before']==(token['digest'] if token else None)
        assert info['resolved']==(token['body']['owed'] if token else [])
        for r,m in info['resolved']:
            assert p['structure'][0]['voicing'][r]==m
            assert any(a==0 and h==2 and k==m for a,b,k,h in notes)
        now=info['after']
        assert c.digest(now['body'])==now['digest']
        b=now['body']
        physical=b['physical']
        assert b['closed']==(keep is None) and b['stages']==index+1
        cut=round((p['bass'][keep][1] if keep else p['length'])*Q)
        time=keyaudit.clock(tempo)
        keys=sorted((a,min(u,cut),m,h) for a,u,m,h in notes if not keep or time(cut)-time(a)>10*MS)
        first=physical['cut']-cut
        piece=[move(r,-first) for r in physical['rows'] if r['tick']>=first]
        assert len(piece)==len(keys)==info['notes'] and sorted(map(identity,piece))==keys
        gap=info['pause_ms']
        assert type(gap) is int and 0<=gap<=80 and (index or not gap)
        if gap:
            tempos.append((cursor,480000))
            cursor+=2*gap
            elapsed+=gap*MS
        starts.append(elapsed)
        absolute_rows.extend(absolute(piece,time,elapsed))
        tempos.extend((cursor+t,u) for t,u in tempo if t<cut)
        rows.extend(move(n,cursor) for n in piece)
        cursor+=cut
        elapsed+=time(cut)
        full_clock=keyaudit.clock(tempos)
        assert full_clock(cursor)==elapsed and absolute(rows,full_clock)==sorted(absolute_rows)
        audit(rows,tempos)
        # Derive expected retention in clock units without inspecting incoming ticks.
        origin=max([0]+[x for x in starts if elapsed-x>=1100*MS])
        recent=keyaudit.clock(physical['tempo'])
        assert physical['cut']>0 and recent(physical['cut'])==elapsed-origin
        assert [origin+recent(x) for x in b['starts']]==[x for x in starts if x>=origin]
        assert not any(n[0]<origin<n[1] for n in absolute_rows)
        assert absolute(physical['rows'],recent,origin)==sorted(n for n in absolute_rows if n[0]>=origin)
        for tick,period in tempo:
            if tick<cut:
                assert recent(first+tick)+origin==starts[-1]+time(tick)
        audit(physical['rows'],physical['tempo'])
        retained=len(physical['rows'])
        swaps=sum('transfer'in n for n in physical['rows'])
        stages.append(dict(seed=cfg['seed'],mode=info['mode'],wait=gap,
                 live_jobs=len(b['starts']),retained=retained,live_exchanges=swaps,
                 full_contacts=len(rows),full_exchanges=sum('transfer'in n for n in rows),
                 full_ms=elapsed/MS,recent_ms=(elapsed-origin)/MS,forgotten=len(rows)-retained,
                 promises=len(info['resolved']),closed=b['closed']))
        tokens.append(deepcopy(now))
        # Corruption of the returned trace must also spoil reader verification.
        info['pause_ms']+=1
        try:
            reader.verified29(p)
        except ValueError:
            pass
        else:
            raise AssertionError('Detached trace accepted')
    return dict(stages=stages,full_clock=c.digest(absolute_rows)),tokens


def tests(tokens,jobs):
    # Canonical serialization of malformed fixtures checks semantic validation
    # separately from stale-payload rejection. These are local application records.
    origin=tokens[0]
    simple=tokens[1]
    cfg,keep=jobs[1]
    def changed(token,mutate,*,refresh=True):
        t=deepcopy(token)
        mutate(t['body'])
        if refresh:
            t['digest']=c.digest(t['body'])
        return t
    def inside(b):
        # Insert a tempo-equivalent marker within an actual sounding key. It
        # changes no clock or physical event but is not a legal prune point.
        piece=b['physical']
        end=piece['cut']
        start=max(n['tick']+1 for n in piece['rows'] if n['end']==end and n['end']-n['tick']>1)
        t=piece['tempo']
        if start not in dict(t):
            u=next(u for k,u in reversed(t) if k<start)
            t.append([start,u])
            t.sort()
        audit(piece['rows'],piece['tempo'])
        b.update(starts=[0,start],stages=2)
    def too_old(b):
        # No emitted state retains a second boundary when its suffix alone
        # already covers the original hand interaction window.
        t=b['physical']['tempo']
        k=t[1][0]
        clock=keyaudit.clock(t)
        assert clock(b['physical']['cut'])-clock(k)>=1100*MS
        b.update(starts=[0,k],stages=2)
    cases={
        'closed':tokens[-1],
        'missing digest':{'body':origin['body']},
        'stale':changed(origin,lambda b:b.update(stages=2),refresh=False),
        'version':changed(origin,lambda b:b.update(version=28)),
        'changed instrument':changed(origin,lambda b:b.update(instrument='organ')),
        'empty state':dict(body={},digest=c.digest({})),
        'wrong type':dict(body=[],digest=c.digest([])),
        'missing physical':changed(origin,lambda b:b.pop('physical')),
        'missing owe list':changed(origin,lambda b:b.pop('owed')),
        'impossible finger':changed(origin,lambda b:b['physical']['rows'][0].update(finger=8)),
        'backwards key':changed(origin,lambda b:b['physical']['rows'][0].update(end=0)),
        'bad tempo':changed(origin,lambda b:b['physical']['tempo'][0].__setitem__(1,0)),
        'empty starts':changed(origin,lambda b:b.update(starts=[])),
        'negative start':changed(origin,lambda b:b.update(starts=[-1,0])),
        'repeated start':changed(origin,lambda b:b.update(starts=[0,0])),
        'starts past cut':changed(origin,lambda b:b.update(starts=[0,b['physical']['cut']+1])),
        'negative stages':changed(origin,lambda b:b.update(stages=-1)),
        'closed not boolean':changed(origin,lambda b:b.update(closed=0)),
        'malformed rank':changed(origin,lambda b:b['owed'][0].__setitem__(0,9)),
        'negative rank':changed(origin,lambda b:b['owed'][0].__setitem__(0,-3)),
        'duplicate promise':changed(origin,lambda b:b['owed'].append(b['owed'][0])),
        'bad promise type':changed(origin,lambda b:b.update(owed=[[0]])),
        'posture not pitches':changed(origin,lambda b:b['last'].update(posture=['invalid'])),
        'two voice guide':changed(origin,lambda b:b['last']['grip'].pop()),
        'missing pace':changed(origin,lambda b:b['last'].pop('pace')),
        'clock inside old note':changed(simple,lambda b:b.update(starts=[0,1])),
        'tempo marker inside held key':changed(origin,inside),
        'impossible retained start':changed(origin,too_old),
        'too few stages':changed(simple,lambda b:b.update(stages=1)),
    }
    tr=next((i for i,r in enumerate(origin['body']['physical']['rows']) if 'transfer' in r),None)
    if tr is not None:
        def alter(b):
            b['physical']['rows'][tr]['transfer']['end']+=1
        cases['exchange duration']=changed(origin,alter)
    results={}
    for tag,value in cases.items():
        original=deepcopy(value)
        try:
            reader.chains(**cfg,continuation=dict(after=value,keep=keep))
        except ValueError as err:
            state='refused'
            why=str(err)[:130]
        except Exception as err:
            state='exception'
            why=type(err).__name__+' '+str(err)[:110]
        else:
            state='accepted'
            why=''
        assert value==original
        results[tag]=dict(status=state,detail=why)
    # A failed trial must not contaminate the next legitimate call.
    p=reader.chains(**cfg,continuation=dict(after=origin,keep=keep))
    assert p['round024']['join29']['after']==tokens[1]
    return results


def threshold(tokens):
    """Isolate the retention inequality on a fixed clock with two real key attacks."""
    from r029 import join29
    report=[]
    state=tokens[0]['body']
    last=dict(state['last'],posture=[],pace=.5)
    for duration in (1099,1100,1101):
        rows=[dict(tick=a,end=b,track=0,hand='L',pitch=m,finger=f) for a,b,m,f in
              [(0,400,48,1),(500,500+duration,43,3)]]
        tempo=[[0,MS],[500,MS]]
        audit(rows,tempo)
        merged=dict(cut=500+duration,start=500,rows=rows,tempo=tempo)
        token=join29.retain(merged,dict(starts=[0],stages=1),dict(instrument='harpsichord'),last,[],False)
        emitted=token['body']['physical']
        expected=0 if duration<1100 else 500
        assert emitted['cut']==merged['cut']-expected
        assert emitted['rows']==[move(n,-expected) for n in rows if n['tick']>=expected]
        audit(emitted['rows'],emitted['tempo'])
        report.append(dict(ms=duration,retained=len(emitted['rows'])))
    return report


def main():
    report=dict(archive=PLAYER,chains={},issues=[],fixtures={})
    jobs=scores()
    for key,seq in jobs.items():
        result,tokens=chain(seq)
        report['chains'][key]=result
        if 'declined' in result:
            report['issues'].append('decline '+key)
        print(key,[(s['live_jobs'],s['wait'],s['forgotten'])for s in result['stages']],flush=True)
        if key=='exchange' and len(tokens)==len(seq):
            report['fixtures']=tests(tokens,seq)
            report['threshold']=threshold(tokens)
            if not any(s['full_exchanges']>s['live_exchanges'] for s in result['stages']):
                report['issues'].append('missing exchange pruning coverage')
    report['issues']+=[k for k,v in report['fixtures'].items() if v['status']!='refused']
    out=HERE/(PLAYER[:12]+'-history.json')
    out.write_text(json.dumps(report,indent=1,allow_nan=False)+'\n')
    print('issues',report['issues'])
    if report['issues']:
        raise SystemExit(1)


if __name__=='__main__':
    main()
