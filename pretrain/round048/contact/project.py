"""Recheck R048 event isolation and exact registered takes without a fresh solve."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import os,sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import capture as c
from pilot import ROUND,PRE
from check import save, key

AUDITIONS=dict(held_up='r030-67-rise',held_down='r030-67-rise',crush='r030-2-arc',
               passing='r030-2-arc',alternate='r024-minor-harpsichord',redistribute='r030-2-arc')


def roundtrip(piece):
    import reader,keyaudit,assess8,record
    from round024.takes import reading
    from r029 import join29
    from r030 import measured30
    from r042 import memory42
    from r024.ledger24 import fingerprint
    take=reading(piece)
    raw=reader.verified48(piece)
    decoded=keyaudit.decode(raw)
    seen=memory42.observations(piece,decoded)
    rendered=join29.judge(piece,{},None,lambda p:take['notes'])
    after=rendered['after']
    assert fingerprint(after['body'])==after['digest']
    assert not rendered['edits'] and not rendered['pause_ms']
    hand=after['body']['physical']
    rows=sorted(hand['rows'],key=key)
    assert rows==sorted(piece['fingering']['assignments'],key=key)
    assert list(map(tuple,hand['tempo']))==list(map(tuple,decoded[1]))
    file=assess8.MemoryFile()
    record.midi(piece,file,record.clock(piece)[0],[(m,x,y,t) for x,y,m,t in map(key,rows)])
    assert file.data==raw
    q=deepcopy(piece)
    q['round024']['join29']=rendered
    measured30.commit(q,[])
    assert measured30.remember(q)==seen
    assert measured30.checked(after['body'])==seen[-measured30.WINDOW:]
    assert fingerprint(after['body'])==after['digest']
    return take,seen


def main():
    assert ROUND=='048'
    c.install()
    import reader,keyaudit
    from r042 import memory42
    parent=c.LOCAL.parent
    proofs={}
    examples={}
    totals=Counter()
    cues=[]
    for job in c.jobs():
        name=job['id']
        datum=c.load(job)
        p=datum['base']
        raw=reader.verified48(p)
        oldpath=parent/c.path(job).name
        data=oldpath.read_bytes()
        assert c.sha(data)==oldpath.with_suffix('.sha').read_text()
        old=c.pickle.loads(c.gzip.decompress(data))
        oldbase=old['base']
        assert reader.verified47(oldbase)==raw
        for attr in ('fingering','actions','structure','counterpoint','voicelines','registration','cadential'):
            assert oldbase[attr]==p[attr]
        if name.startswith('reference-'):continue
        baseline,history=roundtrip(p)
        totals['ordinary']+=1
        memory=p['round024'].get('memory42',{})
        for mode in c.MODES:
            q=datum['public'][mode]
            log=q['strokes24']
            assert log['source_evidence']==p['round024']['evidence']
            assert q['round024'].get('memory42',{})==memory
            if log['status']!='explicit':
                assert reader.verified48(q)==raw
                for k in p.keys()-{'round024'}:
                    assert p[k]==q[k],(name,mode,k)
                totals['unchanged']+=1
                continue
            take,actual=roundtrip(q)
            change=log['change']
            e,i=change['event'],change['slot']
            a=p['structure'][i]
            t,z=round(960*a['t']),round(960*(a['t']+a['d']))
            def fixed(piece):
                return sorted([r for r in piece['fingering']['assignments']
                            if r['track']==0 or not t<=r['tick']<z],key=key)
            assert fixed(p)==fixed(q)
            assert e not in memory42.protected(p)
            assert memory.get('status')!='accepted' or e>memory['event']
            delta=[j for j,(x,y) in enumerate(zip(history,actual,strict=True)) if x!=y]
            assert delta in ([],[e])
            if delta:
                assert history[e]['written']==actual[e]['written']
                assert history[e]['x'][1:]==actual[e]['x'][1:]
                assert history[e]['x'][0]==-actual[e]['x'][0]
                totals['host_activity']+=1
            for entry in memory.get('offers',[]):
                if entry['event']-entry['lag'] not in delta:continue
                revised={v['event']:v for v in memory42.opportunities(q,[],actual)}
                now=revised.get(entry['event'])
                cues.append(dict(job=name,mode=mode,event=e,target=entry['event'],initial=entry['cue'],
                           heard=int(actual[e]['x'][0]+.5),earlier_choice=entry['choice'],
                           replay_choice=now and now['choice']))
            totals['explicit']+=1
            label=name+'-'+mode
            proofs[label]=dict(job=name,event=e,mode=mode,seconds=round(take['bass'][e],5),
                reference=c.sha(raw),variant=c.sha(reader.verified48(q)),different=delta)
            if AUDITIONS[mode]==name:
                examples[mode]=proofs[label]
    assert set(examples)==set(c.MODES[1:])
    report=dict(projection=totals,affected_offers=cues,examples=examples)
    save(c.LOCAL/'projected.json',json.dumps(proofs,sort_keys=True).encode())
    save(c.HERE/'projection048.json',(json.dumps(report,sort_keys=True,indent=2)+'\n').encode())
    print(totals,cues)


if __name__=='__main__':main()
