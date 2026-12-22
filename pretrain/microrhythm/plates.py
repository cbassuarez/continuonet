"""Audible MR04 study index. An execution from a table is not a usage count."""
import json,sys
from hashlib import sha256
import numpy as np
from schulenberg import (ROOT, Q, item, organize, assess10, keyaudit, substitution15,
                         rendered, r, save, record, adapter)
import grace_clock as gc

OUT=ROOT/'local/rhythm/micro-04'
DATA=json.loads((OUT/'inventory.json').read_text())
FORMS={v['id']:v for v in DATA['rows'] if v['school']!='editorial'}
EXTRA={v['id']:v for v in DATA['supplement']}
MODEL=gc.read(OUT/'gestures.json')
NAMES={'Anglebert.pdf':'J.-H. d’Anglebert','Bach-CPE.pdf':'C. P. E. Bach',
       'Bach-JS.pdf':'J. S. Bach','Couperin.pdf':'François Couperin','Marpurg.pdf':'F. W. Marpurg',
       'Diruta.pdf':'Girolamo Diruta','Frescobaldi.pdf':'Girolamo Frescobaldi',
       'Santa-Maria-I.pdf':'Tomás de Santa María','Gasparini.pdf':'Francesco Gasparini'}
GASP='https://s9.imslp.org/files/imglnks/usimg/a/ab/IMSLP275431-PMLP76203-larmonicopratico00gasp.pdf#page='
CPE='https://versuch.cpebach.org/v-html/part-I/chapter-2/section-3/I-2-3-p18.html'


def seed(label):
    return np.random.default_rng(int(sha256(label.encode()).hexdigest()[:8],16))


def shifted(group,offset):
    return [(m,a+offset,b+offset) for m,a,b in group]


def solo(row):
    """Illustrate explicit ratios without reinterpreting a 12:1 preparation as a fast shake."""
    uid=row['id']
    base=2 if uid in ('it-sm-subir-tono','it-sm-baxar-semi','it-sm-quiebro','de-ma-iv27') else 3
    if uid in ('de-ma-iv26','it-sm-127-04-5'): base=1
    if uid=='it-sm-127-04-4':base=0
    def key(j):
        octave,k=divmod(base+j,7)
        m=60+12*octave+[0,2,4,5,7,9,11][k]
        if uid=='it-sm-127-04-5' and k==6:m-=1
        if j==1 and uid in ('de-ma-iv26','de-ma-iv27'):
            m+=-1 if uid.endswith('26') else 1
        return m
    keys=[key(j) for j in row['steps']]
    seq=dict(row)
    note=row['note'].replace(' omitted.', ' omitted from the transcription.').replace('is omitted.', 'is omitted from the transcription.')
    if uid=='it-sm-127-04-5':
        note+=' Listen for B♭ at the low point and again an octave higher.'
    if uid in ['fr-a-108','fr-a-207','fr-a-208','fr-a-303']:
        seq['hold']=[int(uid=='fr-a-303')]
    w=row['weights']
    if w:
        seq['measured']=True
        unit=.094
        if row['family']=='division' and row['school']=='iberian':unit=.18
        elif len(w)==2:unit=1.12/sum(w)
        elif uid in ('de-ma-v13','de-ma-v14'):unit=.185
        elif uid in ('de-ma-v05a','de-ma-v05b','de-cpe-v72b'):unit=.076
        elif len(w)<=4 and sum(w)<=5:unit=.141
        if any(a==b for a,b in zip(keys,keys[1:])):unit=max(unit,.16)
        span=unit*sum(w)
        note+=' · Written proportions '+'∶'.join(map(str,w))+'.'
    else:
        seq.update(quick=len(keys)==2,unit=.106)
        span=.76+len(keys)*.107
        note+=' · Timing supplied for this illustration.'
    events=gc.contacts(seq,keys,span,seed(uid),MODEL,adapter.model())
    if not events:
        raise ValueError('duration')
    if uid in ('fr-c-24','de-js-12','de-ma-v04') or uid.startswith('it-fresc-'):
        # The first key is already down. Add time at its head, never another attack.
        events=shifted(events,.32)
        events[0]=(events[0][0],0,events[0][2])
        span+=.32
        note+=' The first key sounds for an additional 320 ms to suggest the lead-in.'
    if uid=='de-cpe-v70b':
        events=[(events[0][0],0,events[0][2]+.36)]+shifted(events[1:],.36)
        span+=.36
        note+=' The first note lasts an extra 360 ms here.'
    if 'next_step' in row:
        m=key(row['next_step'])
        if keys[-1]==m:
            events[-1]=(*events[-1][:2],span-.057)
        events.append((m,span,span+.49))
        note+=' The separate destination is sounded here.'
    if uid in ('fr-a-309','fr-a-310','fr-c-20','fr-a-204','fr-a-205','fr-a-209','fr-a-211'):
        cut=uid in ('fr-a-309','fr-a-310')
        pitch=key(0) if cut else key(-3) if uid=='fr-a-211' else keys[0]
        events=[(pitch,0,.24 if cut else .46)]+shifted(events,.54)
        note+=' An illustrative lead note is restored.'
    return events,note


def spread(keys,d=.96):
    return [(m,a,d) for m,a in zip(keys,(0,.061,.108,.168),strict=False)]


def additions():
    def add(uid,family,events,info=None,**fields):
        row=dict(EXTRA.get(uid,{}),**fields)
        row.update(id=uid,family=family,school={'de':'german','fr':'french','it':'italian'}[uid[:2]])
        return row,events,'Illustration · '+(info or row['pitch_function'])
    yield add('it-gas-4','acciaccatura',[(m,0,1.02) for m in (43,59,62,65)]+[(60,0,.112)],
              'Over G, C sounds with B, D and F. The 112 ms lift is a choice here. The text leaves the duration open.',
              source='Gasparini.pdf',label='Acciaccatura · seventh',page=76,url=GASP+'76')
    yield add('it-gas-3','mordente',[(m,0,1.02) for m in (52,64,67,71)]+
              [gc.crushed(66,1.02,seed('gas'),MODEL,exact=True)],
              'The extra F♯ leaves immediately while G remains down. There is only one attack on G.',
              source='Gasparini.pdf',label='Mordente · extra finger',page=74,url=GASP+'74')
    yield add('de-cpe-short','approach',
              gc.contacts({'quick':True},[66,67],1.,seed('quick'),MODEL,adapter.model()),
              'One way into G. This is a short Vorschlag, with a MIDI-derived release.',
              source='Bach-CPE.pdf',label='Kurzer Vorschlag',url=CPE,page=None)
    yield add('de-cpe-anschlag','double approach',[(66,0,.061),(69,.07,.144),(67,.153,1.)])
    yield add('de-cpe-slide','slide',[(64,0,.068),(66,.079,.147),(67,.154,1.)])
    yield add('de-cpe-schnell','upper return',[(67,0,.061),(69,.074,.148),(67,.161,1.)])
    yield add('de-ma-v12','extra finger',[(66,0,.055),(67,0,1.)])
    yield add('fr-c-asp','early release',[(64,0,.45),(66,.5,.67),(67,1,1.65)])
    yield add('fr-c-sus','delayed arrival',[(64,0,.45),(66,.5,.96),(67,1.21,1.65)])
    for j,pitches in enumerate(([60,64,67],[67,64,60],[60,64,67,72],[72,67,64,60])):
        yield add('fr-a-'+str(305+j),'chord spread',spread(pitches))
    yield add('fr-a-301','held entry',[(60,0,1.),(64,.126,1.)])
    yield add('fr-a-302','held entry',[(60,0,1.),(64,.098,1.),(67,.274,1.)])


def fingers(midi):
    notes,tm,q=keyaudit.decode(midi)
    phys=keyaudit.scan(notes,tm,q)
    if not phys['passed']:
        raise ValueError(str(phys['violations'][:2]))
    plan=substitution15.solve(notes,tm,q)
    if not plan['passed'] or not substitution15.verify(notes,tm,q,plan['assignments']):
        raise ValueError('fingering')
    return plan


def produce(row,events,note,render):
    uid=row['id']
    d=max(e for m,t,e in events)
    p=dict(actions=[],bass=[[36,0,d,1]],trajectory=[dict(mpb=1000000)],plans=[],
           meter=4,sig=0,key='C',instrument='harpsichord',length=d)
    for pitch,a,b in events:
        item(p,pitch,a,b,uid.startswith('it-gas-') and pitch<54)
    organize(p)
    midi=assess10.encode(p)
    plan=fingers(midi)
    dest=OUT/'plates'/uid
    v=[(a['m'],round(.13+a['on'],5),round(.13+a['end'],5)) for a in p['actions']]
    duration=r.frames(.13+d+.59)/r.SR
    if render:
        dest.with_suffix('.mid').write_bytes(midi)
        x=rendered(p,midi)[:r.frames(duration)].copy()
        x[-r.frames(.12):]*=np.linspace(1,0,r.frames(.12))[:,None]
        peak=float(abs(x).max())
        assert peak>.001 and np.isfinite(peak)
        args,buf=r.audio(x*min(1.4,.73/peak))
        r.ff('-v','error','-y',*args,'-map_metadata','-1','-b:a','128k',str(dest.with_suffix('.mp3')),data=buf)
    return dict(id=uid,source=NAMES[row['source']],school=row['school'].title(),
                label=row['label'],page=row['page'],family=row['family'],note=note,
                mp3='plates/'+uid+'.mp3',duration=duration,events=v,url=row['url']),plan


def build(render):
    (OUT/'plates').mkdir(exist_ok=True)
    examples=[]
    failed={}
    plans={}
    for row in [*additions(),*FORMS.values()]:
        uid=(row[0] if isinstance(row,tuple) else row)['id']
        try:
            v=row if isinstance(row,tuple) else (row,*solo(row))
            example,plans[uid]=produce(*v,render)
            examples.append(example)
        except ValueError as ex:
            failed[uid]=str(ex)
            print(uid,str(ex),flush=True)
    print(len(examples),'passed',len(failed),'failed',flush=True)
    if render:
        save(OUT/'examples.json',examples)
        save(OUT/'plates-check.json',dict(excluded=failed,fingers=plans))


if __name__=='__main__':
    build('--render' in sys.argv)
