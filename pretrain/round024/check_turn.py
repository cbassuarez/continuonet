"""Replay controls and changes for an explicit single left-hand turn."""
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
CASES={
 'short': ('C',4,70,'C3:53*2 E3:6 D3:53 | G2:53*2 C3:53*2'),
 'low': ('C',4,70,'C2:53*2 E2:6 D2:53 | G2:53*2 C2:53*2'),
 'seventh': ('Cm',4,76,'C3*2 F2:6*2 | Ab2:763*2 G2:85n3*2'),
 'sixth': ('Bm',3,68,'E3:53*2 F#3:#3*2 G3:6*2 | F#3:#3*3'),
 'dance': ('G',3,75,'G2:53*1.5 B2:6*1.5 | C3:53*1.5 D3:53*1.5 | E3:6*1.5 C3:53*1.5 | D3:53*3 | G2:53*3'),
 'wide': ('C',4,70,'G2 D3 F3 A3 | C3*4'),
 'busy': ('C',4,156,'G2 D3 F3 A3 | C3*4'),
 'suspension': ('C',4,70,'G2 D3:54-53 F3:6 G3 | C3*4'),
}


def compare(before,after):
    import reader,keyaudit
    from r024.strokes.strokes24 import _validate
    log=after['round024']['pince']
    a=reader.verified24(before)
    b=reader.verified24(after)
    _validate(after,b)
    assert log['reference']==sha256(a).hexdigest()
    if log['status']=='declined':
        assert a==b and before['fingering']==after['fingering']
        return
    assert a!=b
    selected,=[r for r in log['decisions'] if r['event']==log['event']]
    first,second,back=selected['notes']
    ac,tempo,q=keyaudit.decode(a)
    bc,newtime,k=keyaudit.decode(b)
    assert tempo==newtime and k==q==960
    assert all(before[s]==after[s] for s in ('key','structure','registration','voicelines','counterpoint'))
    change={(first[0],back[1],first[2],0)}
    assert set(ac)-set(bc)==change
    assert set(bc)-set(ac)=={(*first,0),(*second,1),(*back,1)}
    def fingers(p):
        return {(r['tick'],r['track'],r['pitch']):(r['finger'],r.get('transfer'))
                for r in p['fingering']['assignments']}
    old,new=fingers(before),fingers(after)
    assert all(new[key]==v for key,v in old.items())
    physical=reader.performance(after)['summary']['physical']
    assert not physical['unresolved_exact'] and not physical['missing']
    tick=keyaudit.clock(tempo)
    ms=lambda x,y:(tick(y)-tick(x))/(1000*q)
    return dict(event=log['event'],fingers=log['fingers'],return_ms=ms(first[0],back[0]),
        sustain_ms=ms(back[0],back[1]),share=ms(back[0],back[1])/ms(first[0],back[1]))


def main(player):
    os.chdir(player)
    sys.path.insert(0,str(player))
    import reader
    from r024.bank import turn24
    counts=Counter()
    outcomes={}
    changes=[]
    for name,(key,meter,bpm,text) in CASES.items():
        ar=outcomes[name]=Counter()
        for seed in (813,814,815,816,24701,24702,24703,24704):
            cfg=dict(text=text,key=key,meter=meter,bpm=bpm,seed=seed)
            try:
                p=reader.chains(**cfg)
            except reader.NoReading:
                ar['source_decline']+=1
                continue
            for rank in ('lower','transfer','lower_clock'):
                q=turn24.apply(p,rank=rank)
                result=compare(p,q)
                log=q['round024']['pince']
                ar[rank+'_'+log['status']]+=1
                if rank=='lower':
                    counts.update(r['reason'] for r in log['decisions'] if r['reason'])
                if result:
                    assert result['sustain_ms']>=309 and result['share']>=.549
                    assert name not in ('low','seventh','sixth','busy')
                    changes.append(dict(result,name=name,seed=seed,rank=rank))
                if seed==813:
                    assert reader.verified24(q)==reader.verified24(reader.chains(**cfg,pince=dict(rank=rank)))
    assert outcomes['short']['lower_explicit']
    cfg=dict(text=CASES['short'][-1],key='C',meter=4,bpm=70,seed=813)
    for other in (dict(instrument='organ'),dict(florid=0),dict(light=[2])):
        s=reader.chains(**cfg,**other)
        assert not compare(s,reader.chains(**cfg,**other,pince={}))
    for other in (dict(pince=dict(event=-1)),dict(pince=dict(rank='foo')),dict(pince={},stroke={})):
        try:
            reader.chains(**cfg,**other)
        except ValueError:
            pass
        else:
            raise AssertionError(other)
    report=dict(model=player.name,outcomes=outcomes,vetoes=counts,changes=changes)
    (HERE/'bank/turns.json').write_text(json.dumps(report,indent=2)+'\n')
    print(outcomes,counts)


if __name__=='__main__':
    main(Path(sys.argv[1]).resolve())
