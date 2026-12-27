"""Trace all the new terminal exercises on the unmodified public entry point."""
from pathlib import Path
import sys,json,gzip
from collections import Counter
D=Path(__file__).resolve().parent;PRE=D.parent
sys.path.insert(0,str(PRE/'round076'))
import panel76 as test
from panel76 import pan,run
OUT=D.parents[1]/'local/round077/terminal'
def inputs(arm):
    if arm in ('original','offset'):
        for key in test.KEYS:
            for c,d in test.sample(key,0 if arm=='original'else 6):
                if c['passes']==1:yield 'seventh',c,d
        return
    for j in range(120):
        group=('seventh','sixth','ascending')[j//40]
        if arm not in ('independent',group):continue
        cols=('Cm','C3*2 F2:6*2','Ab2:763','G2','n')if group=='seventh'else (
              'Em','E3*2 G2:6*2','C3:6' if group=='sixth'else 'A2:853','B2','#')
        key,opening,old,new,alt=cols
        instrument='organ' if j%5==0 else 'harpsichord'
        d=1+j%3;rate=[61,76,97,113][(j//3)%4]
        for degree in ('V','v'):
            fig='85'+(alt if degree=='V'else '')+'3'
            c=dict(text=f'{opening} | {old}*{4-d} {new}:{fig}*{d}',key=key,meter=4,seed=772000+j,
                   instrument=instrument,passes=1,school='continuo',bpm=rate,timing='micro')
            yield group,c,degree
def capture(c,degree,family):
    import reader,keyaudit,substitution15
    from r055 import guard55
    from r044 import back44
    try:p=reader.chains(**c)
    except ValueError as e:return dict(refusal=str(e)[:110])
    raw=reader.verified24(p)
    ns,tempo,ppq=dec=keyaudit.decode(raw)
    assigned=p['fingering']['assignments']
    assert ppq==960 and keyaudit.scan(*dec)['passed'] and substitution15.verify(*dec,assigned)
    assert sorted((n['tick'],n['end'],n['pitch'],n['track'])for n in assigned)==ns
    doc=reader.performance(p)
    assert doc['midi']==pan.sha(raw) and c['key']==doc['primary']
    assert all(v['primary']==p['key']for v in doc['events'])
    before,final=p['structure'][-2:]
    assert len(p['structure'])==4 and final['event']==3
    a=round(960*before['t']);t=round(960*final['t']);end=t+round(960*final['d'])
    b=final['b'];pc=b%12;third=4 if degree=='V'else 3
    root=test.KEYS[c['key']][-1]if c['key']in test.KEYS else 11
    assert pc==root and final['degrees'][3]==(pc+third)%12
    assert (t,b) in [(x,m)for x,y,m,h in ns if h==0]
    at=t+(end-t)//5
    early={(m-b)%12 for x,y,m,h in ns if h==2 and x<=at<y}
    allpcs={(m-b)%12 for x,y,m,h in ns if h==2 and y>t}
    clock=keyaudit.clock(tempo)
    def ms(x,y):return round((clock(y)-clock(x))/(1000*ppq),4)
    hits=sorted([x,y,m]for x,y,m,h in ns if h==2 and x>=t)
    tone=doc['events'][-1]
    tr=p['round024'];r=tr.get('performance54',{});e=r.get('ending')
    try:
        overlap=[round(k/960000,3) for k in guard55.coverage(p,2)] if family=='seventh'else []
    except ValueError:overlap=[0,0]
    last=max(x for x,y,m,h in ns if y>t and h==2)
    sounding=[(y,m,h)for x,y,m,h in ns if x<=last<y]
    chord={m for y,m,h in sounding if h==2}==set(final['voicing'])and any(m==b and h==0 for y,m,h in sounding)
    ring=ms(last,min(y for y,m,h in sounding if h in (0,2)))if chord else 0.
    prior=[n for n in assigned if n['tick']<t or n['track']!=2]
    faults=next((q['faults']for q in tr['details']['approaches'] if q['slot']==2),[])
    return dict(raw=doc['midi'],identity=pan.fp([p['key'],p['expanded'],p['registration'],p['bass'],p['meter']]),
        tempo=pan.fp(tempo),bass=pan.fp([n for n in assigned if n['track']!=2]),
        previous=prior,grips=[s['voicing']for s in p['structure']],starts=[a,t,end],contacts=len(ns),
        contactsAtEnd=hits,entry=third in early and 7-third not in early,opposite=7-third in allpcs,
        duration=ms(t,end),lastMs=ms(t,last),ring=ring,overlap=overlap,
        destination=tone['destination'],labels=tone['cadences'],faults=faults,
        fulfilled=[x for x in back44.motions(p)if back44.physical(p,x)],
        misses=[x for x in back44.motions(p)if not back44.physical(p,x)],
        reserved=tr.get('arrival24',{}).get('preparation77'),
        ending=e,status=r.get('status'),refused=r.get('attempts'),desired=r.get('wanted_end'),
        strokes=p['voicelines'][-1].get('ending54'))
def path(v,arm):return OUT/(v+'-'+arm+'.json.gz')
def collect(v,arm):
    src=run.init(v)
    entries=[];total=Counter()
    for fam,c,d in inputs(arm):
        r=capture(c,d,fam)
        entries.append(dict(score=c,family=fam,degree=d,reading=r))
        total['calls']+=1
        if 'refusal'in r:total['refused']+=1
        elif r.get('ending'):total[r['ending']['mode']]+=1
        if len(entries)%12==0:print(v,arm,total,flush=True)
    doc=dict(archive=src['after_sha256'],arm=arm,script=pan.sha(Path(__file__).read_bytes()),
             plan=pan.sha((D/'HELD.md').read_bytes()),entries=entries)
    run.write(path(v,arm),doc)
def read(v,arm):
    doc=json.loads(gzip.decompress(path(v,arm).read_bytes()))
    assert doc['script']==pan.sha(Path(__file__).read_bytes()) and doc['plan']==pan.sha((D/'HELD.md').read_bytes())
    assert doc['archive']==json.loads((PRE/('round'+v)/'candidate.json').read_bytes())['after_sha256']
    assert [(r['family'],r['score'],r['degree'])for r in doc['entries']]==list(inputs(arm))
    return doc['entries']
if __name__=='__main__':
    for a in sys.argv[2:]:collect(sys.argv[1],a)
