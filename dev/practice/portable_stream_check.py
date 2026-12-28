"""Read the keyboard release receipts from portable_stream.py.

Use --round 167 for the independent named recall and physical hand checks.
--partial reads only completed captures, without writing a summary.
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
import traceback

sys.path.insert(0,str(Path(__file__).resolve().parent))
from portable_stream import KEYBOARDS, R167, ZIP167, folder, load, options, port

ARMS=('first','second','both')


def fingerprint(x):
    return sha256(json.dumps(x,sort_keys=True,allow_nan=False,separators=(',',':')).encode()).hexdigest()


def tokens(s):
    return s.replace('|',' ').split()


def near(a,b):
    return abs(a-b)<1.e-8


def statement(witness,played,notes,limit):
    """Derive a fresh named record from physical rows and match it to playback."""
    origin=witness['start']
    stop=witness['cut']
    tempo=witness['tempo']
    assert stop>origin and tempo[0][0]==0
    assert all(a[0]<b[0] for a,b in zip(tempo,tempo[1:]))
    def seconds(tick):
        spent=0
        for i,(start,period) in enumerate(tempo):
            if start>=tick:
                break
            end=tempo[i+1][0] if i+1<len(tempo) else tick
            spent+=(min(tick,end)-start)*period
        return spent/960000000
    zero=seconds(origin)
    keys=[]
    expected=[]
    for t,m,track,u,hand in witness['rows']:
        assert origin<=t<u<=stop
        assert (track==2 and hand=='R') or (track in (0,1) and hand=='L')
        expected.append((m,seconds(t)-zero,seconds(u)-zero))
        if track==2:
            keys.append([t-origin,m])
    keys.sort()
    assert all(a<b for a,b in zip(keys,keys[1:]))
    for actual,signed in zip(sorted(notes),sorted(expected),strict=True):
        assert actual[0]==signed[0] and near(actual[1],signed[1]) and near(min(actual[2],limit),signed[2])
    assert (round(sum(m for _,m in keys)/len(keys)) if keys else 0)==played[3]
    return dict(ticks=stop-origin,keys=keys)


def audit(row,report):
    c=row['config']
    named=row['meta'].get('recall',False)
    if named:
        assert row['meta']['checkpoint']==R167 and row['meta']['archive']==ZIP167
        report.update(focusChecks=0,recallChecks=0,crossStrainChecks=0,physicalUpperAttacks=0)
    form=c['form']
    order=form['order']
    counts=form['counts']
    assert ''.join(order)=={'binary':'AABB','rondeau':'ABACA'}[form['kind']]
    words=tokens(c['text'])
    n=sum(counts)
    assert len(words)==n
    expected=order*2
    score=fingerprint([form,c['text'],c['key'],c['meter']])
    first,second,both=[row[z]['result'] for z in ARMS]
    report['order']=''.join(expected)
    report['previous']=[expected[:i].count(k) for i,k in enumerate(expected)]
    report['segments']=len(expected)
    report['previewContacts']=0
    report['clippedReleases']=0
    report['returnedContacts']=len(both['notes'])
    report['bass']=len(both['bass'])
    report['pauses']=[]
    assert row['first']['parts']+row['second']['parts']==row['both']['parts'],'native section inputs or outputs differ'
    assert second['join29']['after']==both['join29']['after'],'terminal hand'
    assert len(first['bass'])==n+1 and first['bass'][n]==first['length']
    assert all(a<first['length']-.01 and b<=first['length'] for _,a,b,_ in first['notes'])
    assert len(second['bass'])==n and len(both['bass'])==2*n
    assert first['join29']['before'] is None and both['join29']['before'] is None
    assert second['join29']['before']==first['join29']['after']['digest']
    assert first['join29']['keep']==n
    assert second['join29']['keep'] is None and both['join29']['keep'] is None
    archive=first['join29']['after']['body']
    assert archive['strains']['score']==score and set(archive['strains']['heard'])==set(order)
    assert archive['form106']==archive['strains']['heard'][order[0]]
    for arm in ARMS:
        r=row[arm]['result']
        hand=r['join29']
        assert hand['after']['digest']==fingerprint(hand['after']['body'])
        assert hand['after']['body']['closed']==(arm!='first')
        assert r['trace']['kind']==form['kind']
        assert r['seed']==(row['continuedSeed'] if arm=='second' else c['seed'])
        assert r['sha256']==fingerprint([r[k] for k in ('notes','bass','length')])
        assert all(0<=a<b<=r['length']+1.e-9 for _,a,b,_ in r['notes'])
        assert r['bass'][0]==0 and all(a<b for a,b in zip(r['bass'],r['bass'][1:]))
        assert hand['pause_ms']==r['trace']['sections'][0]['pause_ms']
        if arm!='second':
            assert hand['pause_ms']==0
        assert len(r['trace']['sections'])==len(order)*(2 if arm=='both' else 1)
    # Verify the whole two-pass reading against every native segment before
    # comparing the transport's independently joined round.
    starts=0
    elapsed=0.
    contacts=0
    history={}
    recall={}
    previousHand=None
    stream=first['trace']['sections']+second['trace']['sections']
    parts=row['both']['parts']
    trace=both['trace']['sections']
    for i,(label,count,p,s,segment) in enumerate(zip(expected,counts*2,parts,trace,stream,strict=True)):
        last=i+1==len(expected)
        req=p['request']
        native=p['result']
        prior=req['continuation']['after']
        join=native['join29']
        exit_=join['after']
        offset=n if i>=len(order) else 0
        shifted=dict(segment,first=segment['first']+offset,stop=segment['stop']+offset)
        # Organ diagnostic times subtract the request origin and round to
        # microseconds. Crossing a half-unit is possible at a later origin.
        # Record these cases. Require exact rank bits on all played notes.
        if shifted.get('organ')!=s.get('organ'):
            original=shifted['organ']
            shifted['organ']=original.copy()
            for key,unit in (('start',1e-6),('stop',1e-6),('entry_ms',.001),('exit_ms',.001)):
                before,after=original.get(key),s['organ'].get(key)
                if before!=after:
                    assert abs(before-after)<=unit+1e-12
                    report.setdefault('organRounding',[]).append(
                        dict(segment=i,key=key,stream=before,whole=after))
                    shifted['organ'][key]=after
        assert shifted==s
        assert s['first']==starts and s['stop']==starts+count and s['label']==label
        assert p['section'] and req['passes']==1 and req['instrument']==c['instrument']
        assert req['seed']==1+(c['seed']-1+7919*i)%999999
        assert tokens(req['text'])==words[starts%n:starts%n+count]
        more=not last
        cut=count if more else None
        assert join['keep']==req['continuation']['keep']==cut
        assert tokens(req.get('finish',''))==((words*2)[starts+count:starts+count+2] if more else [])
        assert len(native['bass'])==count+2*int(more)
        assert exit_['valid'] and exit_['closed']==last and exit_['instrument']==c['instrument']
        assert s['seed']==native['seed'] and s['midiSHA256']==native['sha256']
        var,=native['variation']
        assert (var['first'],var['stop'])==(0,count)
        assert var['played']==s['played']
        assert s['previous']==var['previous']==expected[:i].count(label)
        assert join['before']==(prior and prior['digest'])
        if i:
            assert prior['valid'] and not prior['closed']
            packet=dict(score=score,heard=history)
            if named:
                packet.update(focus=label,recall=recall)
                assert prior['witness']==previousHand
                report['focusChecks']+=1
                if label in recall:
                    report['recallChecks']+=1
                    if expected[i-1]!=label:
                        report['crossStrainChecks']+=1
            assert prior['strains']==packet
            recalled=prior['form106']
            if label in history:
                old=history[label]
                assert recalled==(dict(old,score=recalled['score']) if last else old)
                assert len(recalled['past'])==s['previous']
            else:
                assert recalled is None
        else:
            assert prior is None
        if more:
            played=exit_['form106']
            assert played['past']==history.get(label,{}).get('past',[])+[s['played']]
            history[label]=played
        if i+1==len(order):
            assert archive['strains']['heard']==history
            assert near(first['length'],elapsed+join['pause_ms']/1000+native['bass'][cut])
        assert type(s['pause_ms']) is int and 0<=s['pause_ms']<=80
        assert s['pause_ms']==join['pause_ms']
        report['pauses'].append(s['pause_ms'])
        elapsed+=s['pause_ms']/1000
        limit=native['bass'][count] if more else native['length']
        assert both['bass'][starts:starts+count]==[elapsed+t for t in native['bass'][:count]]
        heard=[z for z in native['notes'] if not more or z[1]<limit-.01]
        if named:
            previousHand=exit_['witness']
            actual=statement(previousHand,s['played'],heard,limit)
            report['physicalUpperAttacks']+=len(actual['keys'])
            if more:
                recall[label]=actual
            if i+1==len(order):
                assert archive['strains']['focus']==order[0]
                assert archive['strains']['recall']==recall
                assert fingerprint(archive['physical'])==previousHand['digest']
        report['previewContacts']+=len(native['notes'])-len(heard)
        report['clippedReleases']+=sum(z[2]>limit for z in heard)
        assert len(heard)==join['notes']
        ranks=0
        for old,new in zip(heard,both['notes'][contacts:contacts+len(heard)],strict=True):
            m,on,off,rank=old
            assert new[:3]==[m,elapsed+on,elapsed+min(off,limit)]
            if rank!=new[3]:
                assert c['instrument']=='organ' and new[3]==1 and rank==0
                ranks+=1
        assert ranks==(s.get('organ') or {}).get('added',0)
        elapsed+=limit
        contacts+=len(heard)
        starts+=count
    assert starts==2*n and contacts==len(both['notes']) and near(elapsed,both['length'])
    # Performance.add discards the first round's final sentinel and offsets
    # the full finish by its initial verified pause exactly once.
    pause=second['join29']['pause_ms']
    report['outerPause']=pause
    origin=first['length']+pause/1000
    assert near(origin,both['bass'][n]) and near(origin+second['length'],both['length'])
    bass=first['bass'][:-1]+[origin+t for t in second['bass']]
    assert all(near(t,u) for t,u in zip(bass,both['bass'],strict=True))
    notes=first['notes']+[[m,origin+a,origin+b,k] for m,a,b,k in second['notes']]
    peak=0.
    for x,y in zip(notes,both['notes'],strict=True):
        assert x[0]==y[0] and x[3]==y[3]
        peak=max(peak,abs(x[1]-y[1]),abs(x[2]-y[2]))
    assert peak<1.e-8
    report['maxDriftSeconds']=peak
    report['endDigest']=second['join29']['after']['digest']


def inspect(path):
    row=load(path)
    c=row['config']
    report=dict(name=path.name.removesuffix('.json.gz'),instrument=c['instrument'],
                seed=c['seed'],secondSeed=row['continuedSeed'],sha256=sha256(path.read_bytes()).hexdigest(),
                refusals=[],alternatives=[],retries=[],modes=Counter())
    for arm in ARMS:
        request=row[arm]
        if not request:
            report['blocked']='second'
            continue
        parts=request['parts']
        if 'error' in request['result']:
            report['refusals'].append(dict(arm=arm,result=request['result'],segment=len(parts)-1))
        # Only count a native join once. The matching streamed route shares
        # the same witness; retain it separately if a route is refused.
        if arm!='both' and not report['refusals']:
            continue
        for j,p in enumerate(parts):
            if 'error' in p['result']:
                continue
            hand=p['result']['join29']
            report['modes'][hand['mode']]+=1
            if p['request']['seed']!=p['result']['seed']:
                report['retries'].append(dict(arm=arm,segment=j,requested=p['request']['seed'],
                                              issued=p['result']['seed']))
            if hand.get('refusals'):
                report['alternatives'].append(dict(arm=arm,segment=j,
                        issuedMode=hand['mode'],refusals=hand['refusals']))
    if not report['refusals']:
        try:
            audit(row,report)
            report['passed']=True
        except Exception:
            report['exception']=traceback.format_exc()
    return row['meta'],report


def main(seeds,partial=False,number='161'):
    root=folder(number)
    for seed in seeds:
        paths=[p for instrument in KEYBOARDS for p in sorted((root/str(seed)/instrument).glob('*.json.gz'))]
        if not partial:
            assert len(paths)==34,(seed,len(paths))
        results=[]
        meta=None
        for p in paths:
            curr,r=inspect(p)
            if meta is None:
                meta=curr
            assert meta==curr and meta['checkpoint']==(port.R161 if number=='161' else R167)
            assert meta.get('recall',False)==(number=='167')
            if not r.get('passed'):
                print(p,r['refusals'],r.get('exception',''))
            results.append(r)
        passed=[r for r in results if r.get('passed')]
        refusals=Counter(a['reason'] for r in results for z in r['alternatives'] for a in z['refusals'])
        summary=dict(requests=len(results),passed=len(passed),
                     refused=sum(bool(r['refusals']) for r in results),
                     retries=sum(len(r['retries']) for r in results),
                     alternatives=refusals,
                     sections=sum(r['segments'] for r in passed),
                     contacts=sum(r['returnedContacts'] for r in passed),
                     bass=sum(r['bass'] for r in passed),
                     previewDropped=sum(r['previewContacts'] for r in passed),
                     clippedReleases=sum(r['clippedReleases'] for r in passed),
                     outerPauses=Counter(r['outerPause'] for r in passed),
                     pauses=Counter(t for r in passed for t in r['pauses']),
                     drift=max((r['maxDriftSeconds'] for r in passed),default=0))
        if number=='167':
            for key in ('focusChecks','recallChecks','crossStrainChecks','physicalUpperAttacks'):
                summary[key]=sum(r[key] for r in passed)
        print(seed,summary)
        if not partial:
            for k in KEYBOARDS:
                assert len({r['name'] for r in results if r['instrument']==k})==17
            out=root/f'{seed}.json'
            payload=json.dumps(dict(meta=meta,summary=summary,rows=results),
                               ensure_ascii=False,allow_nan=False,indent=1)+'\n'
            if out.exists():
                assert out.read_text()==payload
            else:
                with out.open('x') as h:
                    h.write(payload)


if __name__=='__main__':
    assert __debug__
    args=options(partial=True)
    main(args.seeds,args.partial,args.round)
