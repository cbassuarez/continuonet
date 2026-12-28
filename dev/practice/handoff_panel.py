"""Paired native keyboard audit on original compact exercises.

Run .venv/bin/python -IB dev/practice/handoff_panel.py control
then .venv/bin/python -IB dev/practice/handoff_panel.py trial
No saved performances, fitting, audio, browser or connection to a service.
"""
import argparse
from collections import Counter
from contextlib import nullcontext
from fractions import Fraction
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
OUT=HERE.parents[1]/'local/instrument_practice/handoff/panel'
sys.path.insert(0,str(HERE))
FLAGS=dict(ROUND=120,SPEAK=2,ENTRANCE=2,BOW_RHYTHM=1,SLUR=1,FIGURE=1,INSIDE=1,SECOND=1,UNISSON=1)
PIN='4f134d4cd3f6c2ba8512222fc977adf8a3b8279a822d211ca3a5f7bea99529c2'
for var in ('OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[var]='1'


def cases():
    # One request per setting and input, without automatic seed retries.
    # Each token occupies a bar unless an explicit nominal length is given.
    # name, key, meter, bpm, entry, focus, exit
    table=[
        ('tonicC','C','4/4',52,[],['C3']*4,['F3','G2:7','C3']),
        ('tonicF','F','4/4',52,[],['F3:53']*3,['C3:7','F3']),
        ('tonicGm','Gm','3/4',76,[],['G2']*4,['D3:#3','G2']),
        ('tonicAm','Am','6/8',92,[],['A2:53']*4,['E3:#3','A2']),
        ('tonicEb','Eb','3/2',88,[],['Eb3']*3,['Bb2:7','Eb3']),
        ('tonicEm','Em','6/4',112,['B2:#3'],['E3:53']*3,['B2:#3','E3']),
        ('approachC','C','4/4',76,['G2:7'],['C3']*3,['A2','G2:7','C3']),
        ('approachBb','Bb','3/4',58,['F3:7'],['Bb2:53']*3,['Eb3','F3:7','Bb2']),
        ('dominantG','C','4/4',44,[],['G2']*4,['C3']),
        ('dominantC','F','6/8',78,['F3'],['C3:53']*4,['F3']),
        ('dominantE','Am','4/4',66,['A2','D3'],['E3:#3']*3,['A2']),
        ('dominantA','Dm','3/4',92,['G2'],['A2:5#3']*3,['D3']),
        ('sixthA','C','4/4',60,['C3'],['A2:6']*3,['G2:7','C3']),
        ('sixthEb','Gm','6/8',68,['G2'],['Eb3:63']*3,['D3:#3','G2']),
        ('fourThree','C','4/4',60,['C3'],['G2:4-3','G2','G2'],['C3']),
        ('fiveSix','C','3/4',66,['C3'],['F3','F3:5-6','F3'],['G2:7','C3']),
        ('short','C','4/4',112,[],['C3*1 C3*1 C3*1 C3*1'],['G2:7','C3']),
        ('long','F','4/4',72,['C3:7'],['F3*8','F3*8'],['Bb2','C3:7','F3'])]
    for seed,(name,key,meter,bpm,pre,run,tail) in enumerate(table,73321):
        bar=4*Fraction(meter)
        text=' | '.join(t if '*' in t else f'{t}*{bar}' for t in pre+run+tail)
        start=len(pre)
        stop=start+sum(len(group.split()) for group in run)
        case=dict(text=text,key=key,meter=meter,instrument='harpsichord',seed=seed,tries=1,
                  bpm=bpm,timing='micro',school='diruta',closing='key',style='air',passes=1)
        def one(label,amount,**overrides):
            spec=dict(case,florid=amount,**overrides)
            return dict(name=f'{name}-{label}-{amount:g}',family=name,group=label,
                        start=start,stop=stop,spec=spec)
        group=('changes' if name in ('fourThree','fiveSix') else
               'short' if name=='short' else 'sixth' if name.startswith('sixth') else
               'altered' if name in ('dominantE','dominantA') else 'triad')
        for amount in (.25,1):
            yield one(group,amount)
        if name in ('tonicC','tonicAm','dominantG','sixthEb','long'):
            for amount in (.5,.75):
                yield one(group,amount)
        if name in ('tonicC','short','long'):
            yield one(group,1,bpm=108 if name=='tonicC' else 46) | dict(name=name+'-tempo')
        if name in ('tonicC','approachBb','dominantG','sixthEb','fourThree','long'):
            yield one('organ',1,instrument='organ')
        if name in ('tonicC','dominantG'):
            yield one('off',0)
            yield one('light',1,light=[1])
            yield one('bare',1,hands=[[1,0,1,'bare']])
            yield one('unison',1,hands=[[1,0,1,'unison']])
            yield one('silent',1,silent=[1])


def digest(data):
    return sha256(json.dumps(data,sort_keys=True,allow_nan=False).encode()).hexdigest()


def mount(trial):
    flags=dict(FLAGS,HANDOFF=int(trial))
    for k,v in flags.items():
        os.environ['CONTINUONET_'+k]=str(v)
    import form_test,preview
    files,info=preview.snapshot()
    assert bool(getattr(preview,'HANDOFF',False))==trial
    assert info['checkpoint']==PIN
    with patch.object(preview,'snapshot',return_value=(files,info)):
        api=form_test.bridge()
    return api,dict(flags=flags,session=info['session'],checkpoint=PIN,
                    manifest={k:sha256(v).hexdigest() for k,v in files.items()})


def capture(api,test):
    import assess10,figcheck,figures,keyaudit,record,substitution15
    spec=test['spec']
    assert 73321<=spec['seed']<=73338 and spec['tries']==1
    score=figures.read(spec['text'],spec['key'],4*float(Fraction(spec['meter'])))
    chains=api['reader'].chains
    attempts=[]
    plans=[]
    decisions=[]
    def observe(**kw):
        seq=len(attempts)
        attempts.append(dict(text=kw['text'],seed=kw['seed']))
        assert kw['seed']==spec['seed']
        plan=chains(**kw)
        plans.append((seq,plan))
        return plan
    watch=nullcontext()
    if hasattr(api.get('handoff'),'preserves'):
        guard=api['handoff'].preserves
        def inspect(base,trial,offers):
            accepted=guard(base,trial,offers)
            # Observe a full secondary solve only if one happened. The
            # published bridge result is checked independently below.
            def index(p):
                return {(r['tick'],r['pitch'],r['hand']):r for r in p['fingering']['assignments']}
            first,second=index(base),index(trial)
            deltaKeys=[k for k in sorted(first.keys()|second.keys()) if first.get(k)!=second.get(k)]
            decisions.append(dict(accepted=accepted,offers=sorted(offers),
                base=sha256(assess10.encode(base)).hexdigest(),
                candidate=sha256(assess10.encode(trial)).hexdigest(),
                differences=[(first.get(k),second.get(k)) for k in deltaKeys],
                clockMatched=[t['mpb'] for t in base['trajectory']]==[t['mpb'] for t in trial['trajectory']]))
            return accepted
        watch=patch.object(api['handoff'],'preserves',inspect)
    with patch.object(api['reader'],'chains',observe),watch:
        result=json.loads(api['realize'](json.dumps(spec)))
    row=dict(test=test,attempts=attempts,decisions=decisions)
    if 'error' in result:
        return dict(row,refusal=result['error'])
    assert result['seed']==spec['seed']
    # A handoff candidate can fail a later check. Select the actual schedule
    # by the bridge's published MIDI digest rather than by the call order.
    accepted=[]
    for seq,plan in plans:
        midi=assess10.encode(plan)
        digest_midi=sha256(midi).hexdigest()
        attempts[seq]['sha256']=digest_midi
        if digest_midi==result['sha256']:
            accepted.append((seq,plan,midi))
    assert accepted
    seq,plan,midi=accepted[-1]
    row['issuedPlan']=seq
    raw=keyaudit.decode(midi)
    fingers=plan['fingering']['assignments']
    scan=keyaudit.scan(*raw)
    checked=scan['passed'] and substitution15.verify(*raw,fingers)
    assert raw[2]==960
    fig=figcheck.check(spec['text'],plan['sig'],plan['events'],.01)
    bassOK=(plan['bass']==score['events'] and fig['bass']['pitches_and_onsets_match'] and
            [(m,a) for a,b,m,hand in raw[0] if hand==0]==[
                (m,round(q*960)) for m,q,_,_ in score['events']])
    clock=record.clock(plan)[1]
    at=lambda q:clock(round(q*960)/960)
    assert result['bass']==[at(q) for _,q,_,_ in score['events']]
    index={(f['tick'],f['pitch'],f['hand']):f for f in fingers}
    assert len(index)==len(fingers)==len(plan['actions'])
    prepared=[]
    for action in plan['actions']:
        m,hand=action['m'],action['hand']
        f=index[round(action['on']*960),m,hand]
        assert f['end']==round(action['end']*960)
        prepared.append(dict(m=m,hand=hand,on=at(action['on']),off=at(action['end']),
                             tick=f['tick'],end=f['end'],finger=f['finger'],transfer='transfer' in f))
    notes=result['notes']
    assert all(0<=a<b<=result['length']+1e-8 for m,a,b,_ in notes)
    # Bare and silent instructions can trim, remove or add a written octave
    # after MIDI validation. Count written basses separately from LH octaves.
    bass=[(m,at(q)) for m,q,_,_ in score['events']]
    left={(m,a) for i,(m,a) in enumerate(bass) if i not in spec.get('silent',[])}
    wireBass=[(m,a) for m,a,b,_ in notes if (m,a) in left]
    if not spec.get('silent') and not spec.get('hands'):
        assert [(m,a,b) for m,a,b,_ in notes]==[(n['m'],n['on'],n['off']) for n in prepared]
        assert left.issubset({(n['m'],n['on']) for n in prepared if n['hand']=='L'})
    slots=[]
    for s in score['slots']:
        slots.append(dict(event=s.event,part=s.part,m=s.b,text=s.text,
                          start=at(s.t),stop=at(s.t+s.d),pcs=s.pcs,must=s.must,
                          degrees={str(k):v for k,v in s.degrees.items()}))
    required=[dict(event=i,segment=f['segment'],pc=f['pc'],bass=m,figure=f['figure'],
                   start=at(f['start']),stop=at(f['end']))
              for i,m,_,_,fs in figcheck.parse(spec['text'],plan['sig']) for f in fs]
    return dict(row,sha256=result['sha256'],wire=digest(notes),clock=result['bass'],length=result['length'],
                checked=checked,violations=scan['violations'],bassOK=bassOK,wireBassOK=sorted(wireBass)==sorted(left),
                original=attempts[seq]['text']==spec['text'],prepared=prepared,slots=slots,
                required=required,midiMisses=fig['misses'],notes=notes,written=score['events'])


def coverage(notes,a,b):
    """Actual contacts, clipped to a slot, independent of the sound envelope."""
    hits=sorted((u,v) for _,u,v,_ in notes if u<b and v>a)
    attacks=[u for u,_ in hits if a<=u]
    times=[a]+attacks+[b]
    edge=a
    gaps=[]
    for u,v in hits:
        gaps.append(max(0.,u-edge))
        edge=max(edge,min(v,b))
    gaps.append(b-edge)
    return dict(attacks=len(attacks),carries=sum(u<a for u,_ in hits),
                seconds=b-a-sum(gaps),longestEmpty=max(gaps),
                maxAttackGap=max(v-u for u,v in zip(times,times[1:])),
                firstAttack=attacks[0]-a if attacks else None,
                finalAge=b-max(u for u,_ in hits) if hits else None)


def slot_fact(s,upper,spec):
    a,b=s['start'],s['stop']
    keys=[n for n in upper if n[1]<b and n[2]>a]
    roles={degree:pc for degree,pc in s['degrees'].items() if pc!=s['m']%12}
    def get(pc):
        return [n for n in keys if n[0]>s['m'] and n[0]%12==pc]
    members={k:coverage(get(pc),a,b) for k,pc in roles.items()}
    points=sorted({a,b}|{t for n in keys for t in n[1:3] if a<t<b})
    both=0.
    for u,v in zip(points,points[1:]):
        live={m%12 for m,on,off,_ in keys if m>s['m'] and on<v and off>u}
        if set(roles.values())<=live:
            both+=v-u
    # A short lead into a later chord can be intentional. Keep the actual
    # pitch and overlap separate from literal required-interval compliance.
    foreign=[dict(pitch=m,carry=u<a,on=u,off=v,overlap=min(v,b)-max(u,a))
             for m,u,v,_ in keys if m%12 not in s['pcs']]
    missing=[degree for degree,data in members.items() if data['seconds']<.030-1.e-9]
    masked=(s['event'] in spec.get('silent',[]) or
            any(e==s['event'] for e,_,_,_ in spec.get('hands',[])))
    return dict(event=s['event'],part=s['part'],symbol=s['text'],start=a,stop=b,
                masked=masked,roles=members,missing=missing,foreign=foreign,
                simultaneous=both,total=coverage(keys,a,b),
                octave=coverage(get(s['m']%12),a,b))


def phase(row,start,stop,upper,lower,slots):
    a,b=(row['clock']+[row['length']])[start],(row['clock']+[row['length']])[stop]
    active=[s for s in slots if start<=s['event']<stop]
    test=[s for s in active if not s['masked']]
    def schedule(keys):
        return sorted((m,round(on-a,6),round(off-a,6),rank) for m,on,off,rank in keys if on<b and off>a)
    clock=row['clock'][start:stop]
    tick=round(row['written'][start][1]*960)
    native=[(r['tick']-tick,r['end']-tick,r['m'],r['hand']) for r in row['prepared']
            if r['on']>=a and r['on']<b]
    attacks=sorted((on,m) for m,on,off,_ in upper if a<=on<b)
    groups=[]
    for on,m in attacks:
        if not groups or on-groups[-1][0]>=.060:
            groups.append((on,[]))
        groups[-1][1].append(m)
    times=[a]+[on for on,_ in groups]+[b]
    foreign=[v for s in test for v in s['foreign']]
    stats=dict(slots=len(active),tested=len(test),seconds=b-a,
               right=len(attacks),left=sum(a<=on<b for _,on,off,_ in lower),
               clusters=len(groups),singletons=sum(len(keys)==1 for _,keys in groups),
               stacked=sum(len(keys)>1 for _,keys in groups),
               longestGroupGap=max(v-u for u,v in zip(times,times[1:])),
               transfers=sum(x['transfer'] for x in row['prepared'] if a<=x['on']<b),
               missing=sum(len(s['missing']) for s in test),
               complete=sum(not s['missing'] for s in test),
               simultaneous=sum(s['simultaneous'] for s in test),
               outOfSet=sum(not v['carry'] for v in foreign),
               carriedOutOfSet=sum(v['carry'] for v in foreign),
               outOfSetSeconds=sum(v['overlap'] for v in foreign))
    roles={}
    # Compare spacing of the same interval across bass attacks only when its
    # written pitch class remains the same across the entire unmasked run.
    run=[s for s in row['slots'] if start<=s['event']<stop]
    if len(run)>1 and len(test)==len(active) and len({s['m'] for s in run})==1:
        for degree,pc in run[0]['degrees'].items():
            if all(s['degrees'].get(degree)==pc for s in run):
                roles[degree]=coverage([n for n in upper if n[0]>run[0]['m'] and n[0]%12==pc],a,b)
    return dict(stats=stats,intervals=roles,right=coverage(upper,a,b),
                rightPitches=[m for _,m in attacks],leftPitches=[m for m,on,off,_ in lower if a<=on<b],
                rightTimes=digest(schedule(upper)),leftTimes=digest(schedule(lower)),
                midi=digest(native),offsets=[round(x-a,6) for x in clock+[b]],
                heldThrough=[m for m,u,v,_ in upper if u<a<v])


def analyze(row):
    test=row['test']
    name=test['name']
    if 'refusal' in row:
        return dict(name=name,refusal=row['refusal'])
    spec=test['spec']
    hand={(n['m'],n['on']) for n in row['prepared'] if n['hand']=='L'}
    upper,lower=[],[]
    for n in row['notes']:
        (lower if (n[0],n[1]) in hand else upper).append(n)
    missed=[]
    for r in row['required']:
        if not any(m>r['bass'] and m%12==r['pc'] and min(v,r['stop'])-max(u,r['start'])>.001
                   for m,u,v,_ in upper):
            missed.append(r)
    badMasks=[]
    for i in spec.get('silent',[])+[h[0] for h in spec.get('hands',[])]:
        a,b=row['clock'][i:i+2]
        m=row['written'][i][0]
        actual=sorted(p for p,u,v,_ in row['notes'] if u<b-.01 and v>a+.01)
        expected=[] if i in spec.get('silent',[]) else [m,m+12] if test['group']=='unison' else [m]
        if actual!=expected:
            badMasks.append(dict(event=i,actual=actual,expected=expected))
    facts=[slot_fact(s,upper,spec) for s in row['slots']]
    first,stop=test['start'],test['stop']
    phases=dict(focus=phase(row,first,stop,upper,lower,facts),
                exit=phase(row,stop,len(row['clock']),upper,lower,facts))
    if first:
        phases['entry']=phase(row,0,first,upper,lower,facts)
    edge=row['clock'][stop]
    lead=max((u for _,u,_,_ in upper if u<edge),default=None)
    after=min((u for _,u,_,_ in upper if u>=edge),default=None)
    return dict(name=name,group=test['group'],amount=spec['florid'],
                notes=len(row['notes']),fingers=len(row['prepared']),
                required=len(row['required']),wireMisses=missed,maskMisses=badMasks,
                exitAt=edge,exitAttackGap=(after-lead if None not in (after,lead) else None),
                exitDelay=(after-edge if after is not None else None),
                phases=phases,slots=facts)


def sequence(row,phase):
    test=row['test']
    start,stop=test['start'],test['stop']
    a,b=row['clock'][start],row['clock'][stop]
    return [n for n in row['notes'] if
            (phase=='entry' and n[1]<a) or (phase=='focus' and a<=n[1]<b) or
            (phase=='exit' and n[2]>b)]


def delta(old,new,x,y):
    """Locate changes by pitch, hand and tick, independently of tempo."""
    assert old['test']==new['test']
    t=old['test']
    row=dict(name=t['name'],group=t['group'],amount=t['spec']['florid'])
    if 'refusal' in x or 'refusal' in y:
        return dict(row,oldRefusal=x.get('refusal'),newRefusal=y.get('refusal'))
    def indexed(data):
        return {(n['tick'],n['m'],n['hand']):n for n in data['prepared']}
    a,b=indexed(old),indexed(new)
    phases={}
    for name,p in x['phases'].items():
        q=y['phases'][name]
        shift={k:round(q['stats'][k]-v,7) for k,v in p['stats'].items()}
        phases[name]=dict(wireChanged=sequence(old,name)!=sequence(new,name),
                          differences=[k for k in ('midi','rightPitches','leftPitches','rightTimes',
                                                    'leftTimes','offsets','heldThrough') if p[k]!=q[k]],
                          delta={k:v for k,v in shift.items() if v})
    def describe(new_attack):
        n=b[new_attack]
        slot=next(s for s in new['slots'] if s['start']<=n['on']<s['stop'])
        deg=slot['degrees']
        def fifth(v):
            return v['hand']=='R' and v['m']%12==deg.get('5') and slot['start']<=v['on']<slot['stop']
        # Only a fifth already present at the same onset in the first
        # reading can license a third as an exact simultaneous addition.
        kept=[b[k] for k in a.keys() & b.keys() if fifth(b[k])]
        same=[v for v in kept if v['tick']==n['tick']]
        near=[v for v in kept if abs(v['on']-n['on'])<.060]
        lead=max((v for v in kept if v['on']<=n['on']),key=lambda v:v['on'],default=None)
        fifthLag=(n['on']-lead['on']) if lead else None
        pivot=[v for v in b.values() if v['hand']=='R' and v['m']%12==slot['m']%12
               and v['on']<slot['start'] and v['off']>n['on']]
        bass=[v for v in b.values() if v['hand']=='L' and v['m']==slot['m']
              and v['on']==slot['start'] and v['off']>n['on']]
        prior=max((v for v in a.values() if v['m']==n['m'] and v['hand']==n['hand']
                   and v['tick']<n['tick']),key=lambda v:v['tick'],default=None)
        earlier=None
        if prior:
            current=b.get((prior['tick'],prior['m'],prior['hand']))
            earlier=dict(old=prior,new=current,gap=current and n['on']-current['off'],
                         sameRelease=prior['end']==n['end'],
                         endsInsideSlot=bool(current and current['off']>=slot['start']))
        return dict(note=n,event=slot['event'],part=slot['part'],figure=slot['text'],
                    third=n['m']%12==deg.get('3') and n['hand']=='R',
                    exactFifth=sorted(v['m'] for v in same),nearFifth=sorted(v['m'] for v in near),
                    fifth=lead,fifthLag=fifthLag,pivot=pivot,bass=bass,prior=earlier)
    additions=[describe(k) for k in sorted(b.keys()-a.keys())]
    removed=[a[k] for k in sorted(a.keys()-b.keys())]
    cuts=[dict(before=a[k],after=b[k]) for k in sorted(a.keys() & b.keys())
          if a[k]['end']!=b[k]['end']]
    priorCuts=[e['prior']['old'] for e in additions if e['prior']]
    def joins(e):
        return bool(e['third'] and e['fifth'] and e['fifthLag']<=.080
                    and e['fifth']['off']>e['note']['on'] and e['pivot'] and e['bass']
                    and e['prior'] and e['prior']['endsInsideSlot'] and e['prior']['sameRelease'])
    moved=[dict(tick=k[0],pitch=k[1],before=a[k]['on'],after=b[k]['on'])
           for k in sorted(a.keys() & b.keys()) if a[k]['on']!=b[k]['on']]
    entry=min((e['note']['tick'] for e in additions if e['third'] and e['fifth']),default=None)
    leftTicks=lambda notes:sorted((k,n['end']) for k,n in notes.items() if k[2]=='L')
    leftContacts=lambda notes:sorted((k,n['on'],n['off'],n['transfer'])
                                     for k,n in notes.items() if k[2]=='L')
    decisions=new.get('decisions',[])
    return dict(row,wireChanged=old['wire']!=new['wire'],midiChanged=old['sha256']!=new['sha256'],
                candidates=len(decisions),accepted=sum(d['accepted'] for d in decisions),
                differentBase=sum(d['base']!=old['sha256'] for d in decisions),
                clockChanged=old['clock']!=new['clock'] or old['length']!=new['length'],
                leftChanged=leftContacts(a)!=leftContacts(b),
                leftTicksChanged=leftTicks(a)!=leftTicks(b),
                commonOnsetMoved=len(moved),firstCommonMove=moved[0] if moved else None,
                earlierOnsetMoved=bool(entry is not None and
                    any(k[0]<entry and (k not in a or k not in b or a[k]['on']!=b[k]['on'])
                        for k in a.keys() | b.keys())),
                commonTransfersChanged=sum(a[k]['transfer']!=b[k]['transfer'] for k in a.keys() & b.keys()),
                exitAttackGap=[x['exitAttackGap'],y['exitAttackGap']],exitDelay=[x['exitDelay'],y['exitDelay']],
                additions=additions,removed=removed,releases=cuts,
                otherReleases=sum(d['before'] not in priorCuts for d in cuts),
                thirdWithFifth=sum(bool(e['third'] and e['exactFifth']) for e in additions),
                joinedWithin80ms=sum(joins(e) for e in additions),phases=phases)


def output(path,doc):
    path.write_text(json.dumps(doc,allow_nan=False,indent=1)+'\n')
    print(path,flush=True)


def summarize(raw):
    rows=[]
    buckets={}
    for x in raw['cases']:
        r=analyze(x)
        rows.append(r)
        g=x['test']['group']
        counter=Counter(requests=1)
        if 'refusal' in r:
            counter['refused']+=1
        else:
            c=r['phases']['focus']['stats']
            counter.update(issued=1,checked=r['fingers'],badHands=int(not x['checked']),
                           badBass=int(not (x['bassOK'] and x['wireBassOK'])),
                           textChanged=int(not x['original']),midiMisses=len(x['midiMisses']),
                           wireMisses=len(r['wireMisses']),maskMisses=len(r['maskMisses']),
                           required=r['required'],contacts=r['notes'],focusAttacks=c['right'],
                           clusters=c['clusters'],stacked=c['stacked'],complete=c['complete'],
                           tested=c['tested'],missing=c['missing'],outOfSet=c['outOfSet'],
                           carriedOutOfSet=c['carriedOutOfSet'],simultaneous=c['simultaneous'])
        for key in (g,'all'):
            buckets.setdefault(key,Counter()).update(counter)
    return dict(session=raw['session'],inputs=raw['inputs'],groups=buckets,cases=rows)


def compare(control,trial,report):
    assert control['inputs']==trial['inputs'] and control['checkpoint']==trial['checkpoint']==PIN
    assert control['flags']==dict(FLAGS,HANDOFF=0) and trial['flags']==dict(FLAGS,HANDOFF=1)
    base=summarize(control)
    cases=[];counts={}
    for x,y,u,v in zip(control['cases'],trial['cases'],base['cases'],report['cases'],strict=True):
        r=delta(x,y,u,v)
        cases.append(r)
        c=Counter(requests=1)
        if 'wireChanged' not in r:
            c.update(refusedBefore=int(bool(r.get('oldRefusal'))),refusedAfter=int(bool(r.get('newRefusal'))))
        else:
            c.update({k:int(r[k]) for k in ('wireChanged','midiChanged','clockChanged','leftChanged',
                                            'candidates','accepted','differentBase',
                                            'commonOnsetMoved','commonTransfersChanged','otherReleases',
                                            'earlierOnsetMoved','leftTicksChanged',
                                            'thirdWithFifth','joinedWithin80ms')})
            c.update(added=len(r['additions']),removed=len(r['removed']),releases=len(r['releases']))
            for name,data in r['phases'].items():
                c[name+'Changed']+=int(data['wireChanged'])
                c[name+'MidiChanged']+=int('midi' in data['differences'])
        for key in (r['group'],'all'):
            counts.setdefault(key,Counter()).update(c)
    return dict(control=base['session'],trial=trial['session'],inputs=base['inputs'],groups=counts,cases=cases)


def run(mode,base):
    tests=list(cases())
    assert len(tests)==len({c['name'] for c in tests})==65
    OUT.mkdir(parents=True,exist_ok=True)
    if mode=='analyze':
        raw=json.loads((OUT/base).read_bytes())
        assert digest(tests)==raw['inputs']
        output(OUT/('metrics-'+raw['session'][:12]+'.json'),summarize(raw))
        return
    api,meta=mount(mode=='trial')
    dest=OUT/(mode+'-'+meta['session'][:12]+'.json')
    rows=[]
    for i,test in enumerate(tests):
        try:
            row=capture(api,test)
        except Exception as exc:
            exc.add_note(str(test))
            raise
        rows.append(row)
        print(i+1,test['name'],row.get('refusal',len(row.get('notes',[]))),flush=True)
    payload=json.dumps(dict(**meta,inputs=digest(tests),cases=rows),allow_nan=False)+'\n'
    dest.write_text(payload)
    print(dest,flush=True)
    raw=json.loads(payload)
    report=summarize(raw)
    output(OUT/('metrics-'+meta['session'][:12]+'.json'),report)
    if mode=='trial':
        comparison=compare(json.loads((OUT/base).read_bytes()),raw,report)
        output(OUT/('paired-'+meta['session'][:12]+'.json'),comparison)
        print(dict(comparison['groups']['all']))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Run with assertions enabled')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=['control','trial','analyze'])
    parser.add_argument('--base',default='control-46c02730bdfe.json')
    args=parser.parse_args()
    run(args.mode,args.base)
