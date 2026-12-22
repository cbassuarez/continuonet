"""Confirm MIDI, causal entry changes, matched score, media and suspension coverage."""
from schulenberg_free import (read,save,OUT,ENGINE,digest,keyaudit,validate,priority_runtime,grips04,assess10,
                               sonority9,record,ROOT)
from schulenberg_space import original,adjust,MELODIC
import subprocess,math
from collections import Counter
import numpy as np

def inspect(path,uid):
    p=read(path/'performance.json')
    data=(path/'piece.mid').read_bytes()
    log=read(path/'audit.json')
    ns,tm,q=keyaudit.decode(data)
    clock=keyaudit.clock(tm)
    assert digest(data)==log['midi']
    if log['passed']:validate(uid,p,data,{})
    def sec(t):return clock(t)/q/1e6+.13
    sites=[];melodic=[];chords=[];weak=[];holds=[]
    for k,(s,line) in enumerate(zip(p['structure'],p['voicelines'],strict=True)):
        assert line['slot']==k
        for choice in line.get('priority05',[]):
            if choice['head']!=1:continue
            info=dict(slot=k,beat=s['beat'],offset=choice['tilt'][2],chosen=choice['chosen'])
            if 'previous' in choice:
                assert info['offset']>=max(0,choice['previous'])
                assert choice.get('last') is None or choice['last']<k
                info.update(old=choice['previous'],last=choice['last'],space=choice['space'])
            sites.append(info)
        if line.get('type') in MELODIC and line.get('family')!='plain':
            melodic.append([k,s['beat'],line['type'],line['keys']])
        if 'grip04' in line:chords.append([k,line['grip04']['id']])
        start=round(s['t']*q);end=round((s['t']+s['d'])*q)
        for pc in s['must']:
            spans=sorted((max(a,start),min(b,end)) for a,b,m,h in ns
                         if h and m>s['b'] and m%12==pc and a<end and b>start)
            prev=start;length=0
            for a,b in spans:
                if b>prev:length+=clock(b)-clock(max(prev,a))
                prev=max(prev,b)
            share=length/(clock(end)-clock(start))
            if share<.2:weak.append(dict(slot=k,pc=pc,share=share,start=sec(start)))
        if uid=='51c' and s['text']=='4':
            # Read the written pitches. Over F the fourth in C major is B natural.
            fourth=s['degrees']['4']
            third=p['structure'][k+1]['degrees']['3']
            pair=[(m,n) for a,b,m,h in ns if h==2 and a<start and b==end and m%12==fourth
                  for t,u,n,j in ns if t==end and j==2 and m-n in (1,2) and n%12==third]
            assert pair,(k,s)
            holds.append(dict(slot=k,held=pair[0][0],resolves_to=pair[0][1],at=sec(end)))
    if uid=='51c':assert len(holds)==14
    assert len(weak)==log['summary']['weak']
    return dict(midi=digest(data),total=len(ns),off_bar=sum(x[1]!=0 for x in melodic),melodic=melodic,
        touches=chords,sites=sites,weak=weak,holds=holds,passed=log['passed'],
        stats=log['motions'],length=log['seconds'])


def replay(path,mode):
    audit=read(path/'audit.json')
    priority_runtime.enabled=mode!='off'
    priority_runtime.adjust=adjust(mode) if mode in ('free','floor') else original
    priority_runtime.style=audit['style']
    priority_runtime.trace=[]
    try:
        y=grips04.perform(**audit['config'])
        assert assess10.encode(y)==(path/'piece.mid').read_bytes()
    finally:priority_runtime.adjust=original


def compare(uid,first,second):
    pair=[read(d/'performance.json') for d in (first,second)]
    a,b=pair
    assert a['seed']==b['seed'] and a['expanded']==b['expanded'] and a['bass']==b['bass']
    ns=[keyaudit.decode((d/'piece.mid').read_bytes()) for d in (first,second)]
    assert ns[0][2]==ns[1][2]
    rows=[set(map(tuple,z[0])) for z in ns]
    diff=rows[0]^rows[1]
    if not diff:return dict(identical_midi=ns[0]==ns[1])
    def contacts(events):
        return {(t,k,h) for t,u,k,h in events}
    def changes(x):return [(k,t.get('entry14'),u.get('entry14')) for k,(t,u) in
                              enumerate(zip(x[0]['voicelines'],x[1]['voicelines'],strict=True))
                              if t.get('entry14')!=u.get('entry14')]
    new=contacts(rows[1])-contacts(rows[0])
    lost=contacts(rows[0])-contacts(rows[1])
    def sec(t):return .13+keyaudit.clock(ns[0][1])(t)/(ns[0][2]*1e6)
    first_tick=min(t for t,k,h in new|lost) if new or lost else None
    return dict(identical_midi=False,entries=changes(pair),different_attacks=len(new|lost),
                first_changed_attack=sec(first_tick) if first_tick else None)


def main():
    report={}
    for item in read(OUT/'playlist.json'):
        uid=item['id']; d=OUT/uid
        original_path=d/str(read(d/'selected.json')['seed'])
        modes={'earlier':original_path,'free':d/'free','off':d/'off','floor':d/'floor'}
        results={}
        for mode,path in modes.items():
            results[mode]=inspect(path,uid)
            replay(path,mode)
            if mode!='earlier':results[mode]['diff']=compare(uid,original_path,path)
        report[uid]=results
        print(uid,[(k,len(v['melodic']),len(v['touches']),v['off_bar'],v['weak'])for k,v in results.items()],
              str(results['free']['diff'])[:220],flush=True)
    save(OUT/'performance-audit.json',report)


if __name__=='__main__':main()
