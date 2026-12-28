"""Native projection, reachable grips, silent events, incoming hands and timing interventions."""
from copy import deepcopy
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from form_test import bridge
api=bridge('viol')
from hands import TUNINGS, fingering, pitches, register, shapes, reachable
import string_player as strings
import figures
from meter_profile import contexts, forecast


def read(c):
    result=json.loads(api['realize'](json.dumps(c)))
    assert 'error' not in result,result
    return result


def validate(result,kind):
    assert result['trace']['instrument']==kind
    for g in result['trace']['grips']:
        shape=g['shape']
        assert reachable(kind,shape)
        assert all(0<=v<=.60 for stroke in g['strokes'] for v in stroke['position'])
        assert len({c for c,f in shape})==len(shape)
        assert all(1<=c<=len(TUNINGS[kind]) and 0<=f<=7 for c,f in shape)
        assert pitches(kind,shape)==g['pitches'] and g['written']%12==g['pitches'][0]%12
        stops=[f for c,f in shape if f]
        assert not stops or max(stops)-min(stops)<=3
        fingers=[f for f in g['fingers'] if f]
        assert len(set(fingers))==len(stops)==len(fingers) and all(1<=f<=4 for f in fingers)
        assert len(shape)==1 or (len(shape)==2 and shape[0][0]-shape[1][0]==1)
    # A pitch in separate successive grips never retains an old contact.
    off={}
    for m,a,b,tag in result['notes']:
        course=(tag>>1)&7
        fret=m-TUNINGS[kind][course-1]
        assert 0<course<=len(TUNINGS[kind]) and 0<=fret<=7
        assert (fret==0)==bool(tag&128)
        assert a>=off.get(m,0) and a<b
        off[m]=b


def check(kind):
    base=dict(text='C3*2 G2*2 | A2*1 F2*1 G2*2 | C3*4',key='C',meter=4,passes=1,bpm=80,
              seed=42017,school='couperin',florid=1,instrument=kind,tries=4)
    r=read(base)
    validate(r,kind)
    assert read(base)['notes']==r['notes']
    plain=read(dict(base,florid=0))
    assert all(not g['division'] for g in plain['trace']['grips'])
    silent=read(dict(base,silent=[2],hands=[[0,0,1,'solo']],light=[0,2]))
    assert len(silent['trace']['grips'][0]['shape'])==1
    assert all(b<=silent['bass'][2] or a>=silent['bass'][3] for _,a,b,_ in silent['notes'])
    first=read(dict(base,finish='C3*2 G2*2',continuation=dict(after=None,keep=6)))
    hand=first['join29']['after']
    assert hand['body']['stringHand']['shape']==first['trace']['grips'][-1]['shape']
    assert max(n[2] for n in first['notes'])<=first['bass'][6]
    final=read(dict(base,seed=42018,continuation=dict(after=hand,keep=None)))
    validate(final,kind)
    assert final['join29']['before']==hand['digest'] and final['join29']['after']['body']['closed']
    bad=deepcopy(hand)
    bad['body']['stringHand']['bow']*=-1
    assert 'error' in json.loads(api['realize'](json.dumps(dict(base,continuation=dict(after=bad,keep=None)))))
    # Rescore an identical, frozen harmonic proposal. No differences due to a new keyboard draw.
    proposal=read(dict(base,instrument='harpsichord'))
    assert proposal['sha256']==r['trace']['proposalSHA256']
    def replay():
        trial=deepcopy(proposal)
        strings.project(base,trial,kind,{})
        return json.loads(json.dumps(trial))
    assert replay()['notes']==r['notes']
    weights=strings.bank('hands')[kind]['weights']
    old=weights.copy()
    try:
        weights[:]=[0]*len(weights)
        ablated=replay()
    finally:
        weights[:]=old
    return dict(notes=len(r['notes']),changed_hand=sum(a['shape']!=b['shape'] for a,b in zip(
        r['trace']['grips'],ablated['trace']['grips'],strict=True)),
        changed_attacks=len({tuple(n[:3]) for n in ablated['notes']}^{tuple(n[:3]) for n in r['notes']}),
        changed_tagged=len({tuple(n) for n in ablated['notes']}^{tuple(n) for n in r['notes']}),
        divisions=sum(bool(g['division']) for g in r['trace']['grips']),closed=True,
        schedules=r['sha256'],proposed=proposal['sha256'])


def interventions():
    # Use common draws, without musical retries or differences of hand.
    table=strings.bank('rhythm')['counts']
    down=forecast(table,contexts('air','4/4',0.,1.),4)
    displaced=forecast(table,contexts('air','4/4',.5,1.),4)
    compound=forecast(table,contexts('air','6/8',0.,1.),4)
    assert 0<displaced<down<1 and 0<compound<1 and compound!=down
    def probe(q,t,style='air'):
        s=figures.read('C3*'+str(q),'C',4)['slots'][0]
        seen=[strings.ornament(s,t,'4/4',style,1,strings.Random(i)) for i in range(1000)]
        return sum(map(bool,seen))
    values=[probe(1.5,.8),probe(1.5,1.5),probe(2,1.5),probe(3,1.5)]
    assert values==sorted(set(values)) and probe(1,.8)==0 and probe(3,1.5,'sicilienne')<values[-1]
    return dict(per_thousand=values,dotted=[down,displaced,compound])


def scheduled(kind, draws=512):
    """Hold a single R106 pitch proposal fixed, then intervene at the string hand.

    Give the same opening chord different notation and planned clock time.
    Never use these artificial durations as training examples or labels.
    """
    # Explicit 5/3 keeps an E sounding in the original proposal through
    # the tested window. The unfigured opening instead moves away from E.
    base=dict(text='C3:53*2 G2*2 | C3*4',key='C',meter=4,passes=1,bpm=80,seed=42017,
              school='couperin',florid=1,instrument='harpsichord',tries=4)
    score=read(base)
    span=score['bass'][1]
    def run(written,seconds,style='air'):
        text=f'C3:53*{written:g} G2*{4-written:g} | C3*4'
        c=dict(base,instrument=kind,style=style,text=text)
        def move(t):
            return seconds*t/span if t<span else seconds+(t-span)
        proposal=dict(sha256=score['sha256'],bass=list(map(move,score['bass'])),
                      length=move(score['length']),
                      notes=[[m,move(a),move(b),k] for m,a,b,k in score['notes']])
        changed=set()
        moving=set()
        for seed in range(draws):
            r=dict(proposal,seed=42017+seed)
            strings.project(c,r,kind,{})
            event=r['trace']['grips'][0]
            attacks=[n for n in r['notes'] if n[1]<seconds]
            # There is enough hair for one stroke. A division must add an
            # actual attack within the first host, before the next bass.
            added=len(attacks)-len(event['shape'])
            assert all(n[2]<=seconds for n in attacks)
            assert added==({'rejoin':1,'return':2}[event['division']['kind']] if event['division'] else 0)
            if added==2:
                move=event['division']
                assert [p for p,*_ in attacks]==[48,52,48]
                assert move['contact']['course']==4 and move['contact']['fret']==4
                assert all(k&64 for *_,k in attacks[1:])
                assert attacks[0][2]<attacks[1][1]<attacks[1][2]<attacks[2][1]
                moving.add(seed)
            if added:
                changed.add(seed)
        return changed,moving
    sets=[run(1.5,.8),run(1.5,1.5),run(2,1.5),run(3,1.5)]
    counts={}
    for name,series in zip(('realized','moving'),zip(*sets)):
        counts[name]=list(map(len,series))
        assert all(a<b for a,b in zip(series,series[1:])),counts
        assert not run(1,1.5)[0]
    return dict(draws=draws,**counts)


if __name__=='__main__':
    assert not shapes('viol',38,(52,)) and not shapes('viol',38,(43,48))
    assert fingering(((1,1),(2,7))) is None and fingering(((1,2),(1,3))) is None
    for k in TUNINGS:
        assert all(register(k,m)%12==m%12 for m in range(35,65))
    report={k:check(k) for k in TUNINGS}
    report['interventions']=interventions()
    report['issued']= {k:scheduled(k) for k in TUNINGS}
    print(json.dumps(report,indent=2))
