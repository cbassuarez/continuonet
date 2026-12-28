"""Check support on issued viol notes across repeated forms and long bass values.

Run from the checkout with CONTINUONET_ROUND=120 CONTINUONET_SPEAK=2,
first with CONTINUONET_BOW_RHYTHM=0 then with CONTINUONET_BOW_RHYTHM=1.
Use .venv/bin/python -IB dev/practice/bow_harmony_test.py in each process.
"""
from bisect import bisect_right
from collections import Counter
from fractions import Fraction
import json
import os
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from passage_audit import load, LOCAL, ROOT

EPS = 1e-8
PIN = '4f134d4cd3f6c2ba8512222fc977adf8a3b8279a822d211ca3a5f7bea99529c2'


def cases(api):
    context = dict(instrument='viol',seed=71102,modules=api['modules'])
    forms = json.loads(subprocess.check_output(
        ['node', HERE/'form_test.mjs', '--context'], input=json.dumps(context),
        text=True, cwd=ROOT))
    assert len(forms)==17 and 'Rondeau' in forms
    yield 'Rondeau',forms.pop('Rondeau')
    yield from forms.items()
    # An original long C across one or three internal barlines. Keep enough
    # examples for single courses, adjacent stops and obligatory reversals.
    for width in (8,16):
        for seed in range(96131,96147):
            spec = dict(instrument='viol', seed=seed, bpm=60, meter=4, key='C',
                        style='air', school='diruta', timing='micro', closing='italian',
                        text=f'C3:53*{width} | A2*2 D3*2 | G2:7*2 C3*2 | F2*2 G2*2 | C3*4',
                        florid=1, passes=1, tries=4)
            yield f'C{width}q-{seed}',spec


def run(api,spec):
    # Capture the actual bridge proposal in the same call. Asking for a
    # second reading on the harpsichord would enable extra keyboard rules.
    keyboard=api['_keyboard']
    proposals=[]
    def save(text):
        raw=keyboard(text)
        proposals.append(json.loads(raw))
        return raw
    with patch.dict(api,{'_keyboard':save}):
        issued=json.loads(api['realize'](json.dumps(spec)))
    source,=proposals
    assert 'error' not in issued,issued.get('error')
    assert issued['trace']['proposalSHA256']==source['sha256']
    assert source['bass']==issued['bass'] and source['length']==issued['length']
    assert issued['seed']==source['seed']==spec['seed']
    assert api['string_player'].fingerprint(
        [issued['notes'],issued['bass'],issued['length']])==issued['sha256']
    return issued,source


def failed_lift(api,trial):
    """A rejected upper lift must leave the next grip's incoming bow intact."""
    player=api['string_player']
    play=player.viol_gesture.play
    shape=((6,0),(5,2))
    # Detached D2 + A2. Leaving contact for the attempted lift shortens
    # damping enough to force a reversal right through the intended lift.
    window=(2.02,3.03)
    normal,_,home=play(shape,0,4.04,strong=True)
    missed,blocked,away=play(shape,0,4.04,strong=True,lift=window)
    assert not blocked['division'] and len(normal)==2 and len(missed)==4 and home!=away
    assert blocked['strokes'][0]['off']<window[0]<blocked['strokes'][1]['on']
    cfg=dict(text='D2:53*2 A2*2',style='march',meter=4,key='Dm',florid=1,passes=1)

    def project(allow):
        source=dict(length=6.06,notes=[[69,0.,4.04,0],[76,4.04,6.06,0]],
                    bass=[0.,4.04],seed=96136)
        source['sha256']=player.fingerprint([source['notes'],source['bass'],source['length']])
        offer=player.ornament if allow else lambda *args,**kwargs:None
        with patch.object(player,'ornament',offer), patch.object(player.viol_gesture,'play',wraps=play) as tap:
            hand=player.project(cfg,source,'viol',{},bow_rhythm=trial)
        first,second=source['trace']['grips']
        assert first['shape']==shape and not first['division'] and second['at']==4.04
        call=tap.call_args_list
        lift=call[0].kwargs.get('lift')
        if allow:
            assert all(abs(a-b)<EPS for a,b in zip(lift,window,strict=True))
        else:
            assert lift is None
        assert call[-1].args[1]==4.04
        return source,hand,call[-1].args[3]

    control=project(False)
    candidate=project(True)
    assert control[0]['notes'][:2]==normal and control[2]==home
    if trial:
        assert candidate==control
    else:
        assert candidate[0]['notes'][:4]==missed and candidate[2]==away
        assert candidate[1]!=control[1]
    return dict(rawNotes=len(missed),plainNotes=len(normal),
                reversal=[blocked['strokes'][0]['off'],blocked['strokes'][1]['on']],
                incomingRestored=candidate[2]==control[2],outgoingRestored=candidate[1]==control[1],
                notesAndTraceRestored=candidate[0]==control[0])


def third(g,notes,d,slot,keyboard):
    # Use the actual end of the intermediate note, before the finger
    # seats for the return. The later 'back' onset would overstate support.
    before,middle,after=notes[-3:]
    m,on,off,tag=middle
    assert before[0]==after[0]==g['pitches'][0] and abs(m-before[0]) in (3,4)
    assert m%12 in slot.pcs and m==d['pitch']
    assert on==d['on'] and after[1]==d['back'] and (tag & 64) and (after[3]&64)
    assert abs(on-before[2]-d['seat_s'][0])<EPS
    assert abs(after[1]-off-d['seat_s'][1])<EPS
    course,fret=g['shape'][0]
    assert d['contact']['course']==course and d['contact']['fret']==fret+m-before[0]
    assert 0<=d['contact']['fret']<=4
    relevant=[(n,a,b) for n,a,b,_ in keyboard if n%12==m%12]
    overlap=max((min(b,off)-max(a,on) for n,a,b in relevant),default=0.)
    check=dict(event=g['event'],part=g['part'],pitch=m,on=on,off=off,back=after[1],
               overlapSeconds=max(0.,overlap))
    if overlap<=EPS:
        check['neighbors']=[(n,a,b) for n,a,b in relevant if a<after[1]+.1 and b>on-.1]
    return check


def check(name,c,issued,source):
    import figures
    from hands import TUNINGS,reachable,pitches,fingering
    from viol_gesture import HAIR,TURN
    meter=str(c['meter'])
    beats=float(Fraction(meter))*(4 if '/' in meter else 1)
    slots=figures.read(c['text'],c['key'],beats)['slots']
    grips=issued['trace']['grips']
    cuts=[g['at'] for g in grips]
    assert all(a<b for a,b in zip(cuts,cuts[1:]))
    stops=cuts[1:]+[issued['length']]
    sections=issued['trace'].get('sections',[])
    if 'form' in c:
        assert [s['label'] for s in sections]==c['form']['order']
        assert sections[-1]['stop']==len(issued['bass'])
    # A single time partition covers all rounds. Carry the latest release
    # per physical course across both bow changes and section boundaries.
    by_grip=[[] for _ in grips]
    latest={}
    for note in issued['notes']:
        m,a,b,tag=note
        j=bisect_right(cuts,a)-1
        assert j>=0 and a<b<=stops[j]+EPS
        course=(tag>>1)&7
        assert 1<=course<=6 and latest.get(course,0)<=a+EPS,(name,j,course,latest,note)
        fret=m-TUNINGS['viol'][course-1]
        assert 0<=fret<=7 and (fret==0)==bool(tag&128)
        latest[course]=b
        by_grip[j].append(note)
    counts=Counter(forms=int(bool(sections)),sections=len(sections),notes=len(issued['notes']),
                   returns=sum(s['previous']>0 for s in sections))
    thirds=[]
    for g,slot,notes in zip(grips,slots,by_grip,strict=True):
        shape=tuple(map(tuple,g['shape']))
        d=g['division']
        assert slot.event==g['event'] and slot.part==g['part'] and slot.b==g['written']
        assert reachable('viol',shape) and list(fingering(shape))==g['fingers']
        assert pitches('viol',shape)==g['pitches'] and g['pitches'][0]%12==slot.b%12
        assert max(n[2] for n in notes)==g['until']
        counts['grips']+=1
        if len(shape)==2:counts['doubles']+=1
        if slot.d>beats:counts['long']+=1
        if slot.d>beats and d:
            counts['longDivisions']+=1
            counts['longThird' if d['kind']=='return' else 'longRejoin']+=1
        extra=0
        if d:
            counts[d['kind']]+=1
            if d['kind']=='return':
                assert len(shape)==1
                thirds.append(third(g,notes,d,slot,source['notes']))
                extra=2
            else:
                assert d['kind']=='rejoin' and len(shape)==2
                extra=1
        if 'interior' in g:
            # Verify the new split against the issued upper notes first. Then
            # reconstruct that one contact to test all older obligations below.
            assert len(shape)==2 and not g['slur'] and len(g['pitches'])==2
            receipt=g['interior']
            lo,hi=g['pitches']
            leave,back=receipt['leave'],receipt['back']
            assert .205-EPS<=back-leave<=.360+EPS
            assert hi==receipt['key'] and hi%12 in slot.pcs
            assert any(m%12==hi%12 and on<=back+EPS and end+EPS>=back+.030
                       for m,on,end,_ in source['notes'])
            j,=[j for j,n in enumerate(notes) if n[0]==hi and n[1]==back]
            assert j>0 and notes[j-1][0]==hi and notes[j-1][2]==leave
            assert notes[j][3]==(notes[j-1][3]|64)
            assert notes[j-1][1]+.2<=leave+EPS and back+.2<=notes[j][2]+EPS
            assert any(m==lo and a+.2<=leave+EPS and b+EPS>=back+.2 for m,a,b,_ in notes)
            assert any(x['on']<=notes[j-1][1] and notes[j][2]<=x['off']+EPS
                       for x in g['strokes'])
            notes=notes[:j-1]+[[hi,notes[j-1][1],notes[j][2],notes[j-1][3]]]+notes[j+1:]
            counts['interior']+=1
        assert len(notes)==len(g['strokes'])*len(shape)+extra
        remaining=extra
        for k,stroke in enumerate(g['strokes']):
            a,b=stroke['on'],stroke['off']
            pos,end=stroke['position']
            assert a<b and 0<=min(pos,end)<=max(pos,end)<=HAIR
            assert abs(end-pos-stroke['speed_m_s']*stroke['direction']*(b-a))<EPS
            if k:
                prev=g['strokes'][k-1]
                assert prev['direction']==-stroke['direction'] and prev['position'][1]==pos
                assert abs(a-prev['off']-TURN)<EPS
                counts['reversals']+=1
                if len(shape)==2:counts['doubleReversals']+=1
            this=[n for n in notes if a-EPS<=n[1]<b]
            assert all(n[2]<=b+EPS and bool(n[3]&1)==(stroke['direction']<0)
                       and ((n[3]>>4)&3)==stroke['dynamic'] for n in this)
            assert all(((n[3]>>1)&7) in {s[0] for s in shape} for n in this)
            for index,((course,_),pitch) in enumerate(zip(shape,g['pitches'],strict=True)):
                current=[n for n in this if (n[3]>>1)&7==course]
                assert current[0][0]==current[-1][0]==pitch and abs(current[0][1]-a)<EPS
                if k:assert not current[0][3]&64
                if k+1<len(g['strokes']):assert abs(current[-1][2]-b)<EPS
                if len(current)>1:
                    assert len(current)==1+remaining
                    if d['kind']=='rejoin':
                        assert index==1 and current[1][3]&64
                        assert current[1][1]-current[0][2]>=.055-EPS
                    remaining=0
        assert remaining==0
    return dict(name=name,seed=c['seed'],proposal=source['sha256'],issued=issued['sha256'],
                counts=dict(counts),thirds=thirds)


def main():
    assert __debug__ and os.getenv('CONTINUONET_SPEAK')=='2'
    trial=os.getenv('CONTINUONET_BOW_RHYTHM')=='1'
    api,info=load(None)
    assert info['checkpoint']==PIN
    rollback=failed_lift(api,trial)
    print('Declined lift',rollback,flush=True)
    rows=[]
    totals=Counter()
    failures=[]
    for name,spec in cases(api):
        row=check(name,spec,*run(api,spec))
        rows.append(row)
        totals.update(row['counts'])
        failures.extend(dict(name=name,**x) for x in row['thirds'] if x['overlapSeconds']<=EPS)
        if 'form' in spec:print(name,row['counts'],flush=True)
    label='trial' if trial else 'baseline'
    if os.getenv('CONTINUONET_INSIDE')=='1':
        assert totals['interior']>0
        label='inside-'+info['session'][:12]
    path=LOCAL/f'bow_harmony_{label}.json'
    path.write_text(json.dumps(dict(**info,trial=trial,rollback=rollback,rows=rows,totals=dict(totals),
                                    unsupported=failures),indent=1)+'\n')
    print(path,totals,failures,flush=True)
    assert totals['forms']==17 and totals['long']==32 and totals['doubleReversals']>0
    if trial:
        base=json.loads((LOCAL/'bow_harmony_baseline.json').read_text())
        assert base['checkpoint']==info['checkpoint'] and base['session']!=info['session']
        for old,new in zip(base['rows'],rows,strict=True):
            assert all(old[k]==new[k] for k in ('name','seed','proposal'))
        assert not failures
        for width in (8,16):
            long=Counter()
            for row in rows:
                if row['name'].startswith(f'C{width}q-'):long.update(row['counts'])
            assert long['longThird']>0 and long['longRejoin']>0 and long['doubleReversals']>0
    else:
        assert any(x['name']=='Rondeau' and x['event']==51 for x in failures)


if __name__=='__main__':main()
