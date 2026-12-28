"""Check actual viol contacts at internal and signed outer joins on the paired R120.

.venv/bin/python -IB dev/practice/viol_transition.py
Use --refresh to rerun the form controls through the keyboard as well.
"""
import argparse
from hashlib import sha256
import json
from math import isclose
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from bass_grips import LOCAL, RESOURCES, mount
from viol_transition_patch import install

OUT = LOCAL/'viol_transitions'
SOURCE = 'cb08837e124bfde714e2703d7422f4b8a7ac2d70b97af2791d88fa4a52b68624'
EPS = 1.e-8


def load():
    old, meta = mount()
    import preview, form_test, reader
    files, identity = preview.snapshot()
    assert meta['session'] == identity['session']
    assert not preview.ANCHOR_BASS
    native = reader.chains
    name = 'practice/string_player.py'
    before = sha256(files[name]).hexdigest()
    install(files, preview.serve.edit)
    after = sha256(files[name]).hexdigest()
    with patch.object(preview,'snapshot',return_value=(files,meta)):
        new = form_test.bridge('viol')
    assert reader.chains is native
    assert new['string_player'] is not old['string_player']
    return old, new, dict(source=SOURCE, session=meta['session'], resources=RESOURCES,
                          checkpoint=meta['checkpoint'], old=before, new=after,
                          installer=sha256((HERE/'viol_transition_patch.py').read_bytes()).hexdigest())


def read(api, c, reference=None, *, audit=False):
    """Pass the identical verified keyboard response into both worker projections."""
    keyboard = api['_keyboard']
    calls = []
    def observe(raw):
        request = json.loads(raw)
        if reference is not None:
            assert reference['request'] == request
            value = reference
        else:
            value = dict(request=request, response=json.loads(keyboard(raw)))
        calls.append(value)
        return json.dumps(value['response'],allow_nan=False)
    gesture=api['string_player'].viol_gesture
    play=gesture.play
    states=[]
    def witness(grip,start,span,state=None,**kw):
        out=play(grip,start,span,state,**kw)
        if state:
            states.append((start,state['idle'],out[1]['strokes'][0]['on']))
        return out
    with patch.dict(api,{'_keyboard':observe}), patch.object(gesture,'play',witness if audit else play):
        r = json.loads(api['realize'](json.dumps(c)))
    assert 'error' not in r, r.get('error')
    item, = calls
    kb = item['response']
    assert r['trace']['proposalSHA256'] == kb['sha256']
    assert all(r[k]==kb[k] for k in ('bass','length','seed'))
    assert r['sha256']==api['fingerprint']([r[k] for k in ('notes','bass','length')])
    if 'join29' in r:
        join = r['join29']
        assert join['pause_ms']==kb['join29']['pause_ms']
        after = join['after']
        assert after['digest']==api['fingerprint'](after['body'])
        body = dict(after['body'])
        body.pop('stringHand',None)
        assert body==kb['join29']['after']['body']
        incoming = (c.get('continuation') or {}).get('after')
        assert join['before']==(incoming and incoming['digest'])
    if audit:
        # Verify that even a pause longer than all travel times is credited
        # once. Onset alone cannot distinguish single and double credit.
        predecessor=(c.get('continuation') or {}).get('after')
        prior=predecessor and predecessor['body']['stringHand']['viol']
        off=-(prior['idle']+r['join29']['pause_ms']/1000) if prior else None
        for g in r['trace']['grips']:
            if off is not None and not g.get('unisson'):
                assert any(abs(t-g['at'])<EPS and abs(idle-(g['at']-off))<EPS and
                           abs(on-g['strokes'][0]['on'])<EPS for t,idle,on in states)
            off=g['until']
    return r,item


def near(x,y):
    assert isclose(x,y,abs_tol=EPS),(x,y)


def plane(shape):
    return sum(c for c,_ in shape)/len(shape)


def inspect(c,r,trial):
    import hands
    from viol_gesture import HAIR, TURN
    trace = r['trace']
    sections = trace.get('sections',[])
    join = r.get('join29',{})
    pauses = {s['first']:s['pause_ms'] for s in sections if s['first']}
    if sections:
        assert sections[0]['pause_ms']==join['pause_ms']
    incoming = (c.get('continuation') or {}).get('after')
    prior = incoming and incoming['body']['stringHand']['viol']
    if prior:
        pauses[0]=join['pause_ms']
    shape = prior and prior['shape']
    single = prior and prior.get('singleExit')
    neck = prior and prior['neck']
    last = -(prior['idle']+pauses[0]/1000) if prior else None
    stroke = prior and dict(position=[None,prior['pos']],speed_m_s=prior['speed'],
                            direction=prior['direction'])
    groups, events, i = [], [], 0
    notes = r['notes']
    grips = trace['grips']
    for index,g in enumerate(grips):
        event,part = g['event'],g['part']
        first = g['strokes'][0]['on']
        limit = grips[index+1]['at'] if index+1<len(grips) else r['length']
        group = []
        while i<len(notes) and notes[i][1] < limit-EPS:
            key,on,off,tag = n = notes[i]
            assert first-EPS<=on<off<=limit+EPS and on>=g['at']-EPS
            course = (tag>>1)&7
            fret = key-hands.TUNINGS['viol'][course-1]
            assert 0<=fret<=7 and bool(tag&128)==(fret==0)
            assert any(a==course for a,_ in g['shape'])
            assert any(s['on']-EPS<=on<off<=s['off']+EPS and
                       bool(tag&1)==(s['direction']<0) for s in g['strokes'])
            group.append(n)
            i+=1
        groups.append(group)
        near(max(n[2] for n in group),g['until'])
        near(min(n[1] for n in group),first)
        near(g['until'],g['strokes'][-1]['off'])
        near(g['at']+g['delay_s'],first)
        assert hands.reachable('viol',g['shape'])
        assert list(hands.fingering(g['shape']))==g['fingers']
        assert hands.pitches('viol',g['shape'])==g['pitches']
        for contact in g['contacts']:
            near(contact['length_m'],(hands.SCALE_MM['viol']-hands.fret_mm('viol',contact['fret']))/1000)
        if shape:
            crossing=.016*abs(plane(shape[:1] if single else shape)-plane(g['shape']))
            near(crossing,g['crossing_s'])
            free=first-last
            assert free+EPS>=max(crossing,hands.hand_release('viol',shape,g['shape']))
            if g['slur']:
                assert free<=.035+EPS and stroke['direction']==g['bow'] and not crossing
            else:
                assert free+EPS>=TURN
        if event in pauses and not part:
            pause = pauses[event]/1000
            over = max(0.,last-(g['at']-pause)) if event and last is not None else 0.
            if trial:
                assert over<EPS and not (pause and g['slur'])
                if shape and pause:
                    # Derive the budget again from the prior observed release
                    # and this bass onset, including any silent intervening slots.
                    idle=g['at']-last
                    force=max(x['stop_n'] for x in g['contacts'])
                    target=hands.fret_mm('viol',hands.frame(g['shape']))/1000
                    shift=abs(target-neck)/1.65 if force and neck else 0.
                    press=.006+.007*force if force and shape!=g['shape'] else 0.
                    need=max(TURN,crossing,shift+press,hands.hand_release('viol',shape,g['shape']))
                    near(g['delay_s'],max(0.,need-idle))
                    pos=stroke['position'][1]
                    if idle>=.14:
                        pos=max(0.,pos-.90*(idle-.06))
                    near(g['strokes'][0]['position'][0],pos)
            events.append(dict(event=event,pauseMs=pauses[event],overhangMs=round(over*1000,6),
                               prev=shape,shape=g['shape'],on=first,last=last,delayMs=g['delay_s']*1000,
                               slur=g['slur'],crossingMs=g['crossing_s']*1000))
        for k,bow in enumerate(g['strokes']):
            a,b=bow['position']
            assert 0<=a<=HAIR and 0<=b<=HAIR and bow['off']>bow['on']
            near(b-a,bow['direction']*bow['speed_m_s']*(bow['off']-bow['on']))
            if k:
                near(bow['on']-stroke['off'],TURN)
                near(stroke['position'][1],a)
                assert stroke['direction']==-bow['direction']
            stroke=bow
        shape,single,last,neck=g['shape'],'upperExit' in g,g['until'],g['neck_m']
    assert i==len(notes)
    if join and not join['after']['body']['closed']:
        state=join['after']['body']['stringHand']['viol']
        near(state['idle'],r['bass'][join['keep']]-last)
        near(state['pos'],stroke['position'][1])
        assert state['shape']==shape and state['direction']==stroke['direction']
    return events,groups


def compare(c,r,d,q):
    assert all(r[k]==q[k] for k in ('bass','seed','length'))
    assert r['trace']['proposalSHA256']==q['trace']['proposalSHA256']
    old,a=inspect(c,r,False)
    new,b=inspect(d,q,True)
    for section in q['trace'].get('sections',[])[1:]:
        stop=q['bass'][section['first']]-section['pause_ms']/1000
        assert all(n[2]<=stop+EPS for n in q['notes'] if n[1]<q['bass'][section['first']]-EPS)
    changes=[]
    for left,right,x,y in zip(r['trace']['grips'],q['trace']['grips'],a,b,strict=True):
        assert all(left[k]==right[k] for k in ('event','part','written'))
        if x==y:continue
        changes.append(dict(event=left['event'],part=left['part'],
            count=len(x)!=len(y),pitchSet={n[0] for n in x}!={n[0] for n in y},
            tag=[n[3] for n in x]!=[n[3] for n in y],shape=left['shape']!=right['shape'],
            direction=[s['direction'] for s in left['strokes']]!=[s['direction'] for s in right['strokes']],
            reversals=len(left['strokes'])!=len(right['strokes']),
            timing=[n[1:3] for n in x]!=[n[1:3] for n in y],before=x,after=y))
    if not any(e['pauseMs'] for e in old) and c==d:
        assert r==q
    return dict(seed=r['seed'],old=r['sha256'],new=q['sha256'],keyboard=r['trace']['proposalSHA256'],
                counts=[len(r['notes']),len(q['notes'])],grips=len(a),changes=changes,
                joins=[dict(before=i,after=j) for i,j in zip(old,new,strict=True)])


def forms(old,new,refresh):
    rows=[]
    for seed in (71102,71107):
        path=LOCAL/'sustain/inventory'/('seed-71107' if seed==71107 else '')
        for case in json.loads((path/'native.json').read_bytes())['cases']:
            c=case['spec']
            if not c.get('form'):continue
            cache=OUT/(case['sha256']+'.json')
            item=None if refresh or not cache.exists() else json.loads(cache.read_bytes())
            r,item=read(old,c,item)
            assert r['sha256']==case['sha256'] and r['trace']['proposalSHA256']==case['proposal']
            if not cache.exists():
                cache.write_text(json.dumps(dict(item,session=SOURCE),separators=(',',':')))
            q,_=read(new,c,item,audit=True)
            row=compare(c,r,c,q)
            row['name']=case['name']
            print(seed,case['name'],len(row['changes']),flush=True)
            rows.append(row)
    assert len(rows)==34
    return rows


def streams(old,new):
    rows=[]
    for seed in range(73860,73866):
        c=dict(text='C3:53*8 | G2:7*2 C3*2',meter=4,bpm=60,
               instrument='viol',style='air',school='diruta',key='C',timing='micro',
               closing='italian',passes=1,tries=4,florid=1,seed=seed,silent=[])
        a=b=None
        for turn in range(3):
            end=turn==2
            req={} if end else dict(finish='C3:53*8')
            left=dict(c,**req,continuation=dict(after=a,keep=None if end else 3))
            right=dict(c,**req,continuation=dict(after=b,keep=None if end else 3))
            r,item=read(old,left)
            q,_=read(new,right,item,audit=True)
            assert read(new,right,item)[0]==q
            row=compare(left,r,right,q)
            row['turn']=turn
            a,b=r['join29']['after'],q['join29']['after']
            assert a['body']['closed']==b['body']['closed']==end
            rows.append(row)
    return rows


def repeated_forms(old,new):
    """A signed form includes its outer pause in the first section receipt too."""
    rows=[]
    for seed in range(73866,73874):
        first='C3:53*4 G2:7*2 '+('C3:5-6*2' if seed==73872 else 'C3*2')
        second='F3:53*4 G2:7*2 C3*2'
        c=dict(text=' | '.join([first,first,second,second]),meter=4,bpm=60,instrument='viol',
               style='air',school='diruta',key='C',timing='micro',closing='italian',passes=1,
               tries=4,florid=1,seed=seed,silent=[2,5] if seed==73873 else [],
               form=dict(kind='binary',order=list('AABB'),counts=[3]*4))
        a=b=None
        for turn in (0,1):
            left=dict(c,continuation=dict(after=a,keep=None if turn else 12))
            if not turn:
                left['finish']='C3:53*4 G2:7*2'
            right=dict(left,continuation=dict(left['continuation'],after=b))
            r,item=read(old,left)
            q,_=read(new,right,item,audit=True)
            assert read(new,right,item)[0]==q
            row=compare(left,r,right,q)
            row.update(turn=turn,outerMs=q['join29']['pause_ms'])
            a,b=r['join29']['after'],q['join29']['after']
            assert a['body']['closed']==b['body']['closed']==bool(turn)
            rows.append(row)
    assert {bool(r['outerMs']) for r in rows if r['turn']}=={False,True}
    return rows


def summary(rows):
    joined=[s for r in rows for s in r['joins']]
    changes=[x for r in rows for x in r['changes']]
    return dict(readings=len(rows),joins=len(joined),
                rests=sum(s['before']['pauseMs']>0 for s in joined),
                preOverhangs=sum(s['before']['overhangMs']>0 for s in joined),
                postOverhangs=sum(s['after']['overhangMs']>0 for s in joined),
                earlier=sum(s['after']['delayMs']+EPS<s['before']['delayMs'] for s in joined),
                changed=sum(r['old']!=r['new'] for r in rows),
                grips=sum(r['grips'] for r in rows), changedGrips=len(changes),
                contacts=[sum(r['counts'][k] for r in rows) for k in (0,1)],
                fields={k:sum(v[k] for v in changes) for k in
                        ('timing','count','pitchSet','tag','direction','reversals','shape')})


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--refresh',action='store_true')
    args=ap.parse_args()
    assert __debug__
    OUT.mkdir(exist_ok=True,parents=True)
    old,new,meta=load()
    internal=forms(old,new,args.refresh)
    external=streams(old,new)
    nested=repeated_forms(old,new)
    counts=dict(internal=summary(internal),external=summary(external),nested=summary(nested))
    assert all(0<v['rests']<v['joins'] for v in counts.values())
    assert not any(v['postOverhangs'] for v in counts.values())
    assert counts['internal']['preOverhangs']==13 and counts['internal']['contacts']==[3527,3527]
    assert not any(counts['internal']['fields'][k] for k in ('direction','count','pitchSet'))
    assert counts['external']['earlier']==counts['external']['changed']==counts['external']['rests']
    assert not any(v['fields']['shape'] for v in counts.values())
    print(counts,flush=True)
    report=dict(meta,summary=counts,internal=internal,external=external,nested=nested)
    (OUT/'results.json').write_text(json.dumps(report,indent=1,allow_nan=False)+'\n')


if __name__=='__main__':
    main()
