"""Five-source pretraining for the notes between a given attack and its destination.

Trained counts and the miniature working transcriptions travel together. Decoding
needs no PDFs or access to the original corpora. No listener labels are used.
"""
from pathlib import Path
from collections import Counter,defaultdict
from statistics import mean
from functools import lru_cache
import hashlib,json,math

OUT=Path(__file__).resolve().parents[2]/'local/rhythm/micro-09'
BOOKS=['ganassi','ortiz','dallacasa','bovicelli','rognoni']
MODES=['pool','prior','goal']
TASKS=['pitch','rhythm']


def save(path,x):
    path.write_text(json.dumps(x,indent=1,ensure_ascii=False,allow_nan=False)+'\n')


def letter(n):
    # Chromatic inflections of B, C, E, F etc. can be specified by staff
    # position in the transcription. The generic map assumes C#, Eb, F#, G#, Bb.
    return 7*(n//12)+(0,0,1,2,2,3,3,4,4,5,6,6)[n%12]


def ratio(a,b):
    return 1 if b==a else 0 if b<a else 2


def clip(x,cap=3):return max(-cap,min(cap,x))


def purpose(row,folder):
    # Labels from *source locations*, never inferred from a melodic outline.
    if folder=='ganassi' and row['page'] not in (52,54):return 'division'
    if folder=='dallacasa' and row['page'] in (7,8):return 'division'
    return 'cadence'


def normalize(row,folder):
    k=row['arrival']
    m=row['pitches'];w=row['weights']
    assert len(w)==len(m) and 0<k<len(w) and all(x>0 for x in w)
    if 'steps' in row and len(row['steps'])==len(m):
        pos=row['steps']
    else:pos=list(map(letter,m))
    return dict(purpose=purpose(row,folder),id=row['id'],book=folder.split('-')[0],folder=folder,page=row['page'],file=row['file'],example=row['example'],
         path=[x-pos[k] for x in pos[:k+1]],values=w[:k],reference=m,weights=w,arrival=k,
         tail=[x-pos[k] for x in pos[k+1:]],source=row['source'],note=row['note'])


def load_sources():
    records=[]
    for b in BOOKS+['ortiz-spanish']:
        for r in json.loads((OUT/'books'/b/'rules.json').read_text()):
            with (OUT/'books'/b/r['file']).open('rb') as f:assert f.read(4)==b'%PDF'
            records.append(normalize(r,b))
    assert len({(r['book'],r['id']) for r in records})==len(records)
    return records


def events(row,task):
    x=row['path']+row['tail'];w=row['weights'];k=row['arrival']
    # The structural arrival is supplied, never scored as a pitch target.
    # If the movement continues, keep what happens after touching the goal.
    # The length of the last note is set by the host, outside the fit.
    for i in range(len(x)-1):
        prev=clip(x[i]-x[i-1]) if i else 'start'
        near=clip(k-i,5)
        dist=clip(x[i])
        if task=='pitch':
            if i+1==k:continue
            y=clip(x[i+1]-x[i])+3
            cond=str(prev)
        else:
            if i+2>=len(x):continue
            y=ratio(w[i],w[i+1])
            cond=str(ratio(w[i-1],w[i]) if i else 'start')
        yield y,['*',cond,f'{dist}/{near}',f'{cond}/{dist}/{near}']


def unique(rows):
    seen=set()
    for r in rows:
        key=r['book'],tuple(r['path']),tuple(r['tail']),tuple(round(w/sum(r['weights'][:-1]),6) for w in r['weights'][:-1])
        if key not in seen:
            seen.add(key)
            yield r


def fit(rows,task):
    count=Counter(r['book'] for r in rows if len(r['values'])>1)
    size=7 if task=='pitch' else 3
    tables=[defaultdict(lambda:[0.]*size) for _ in range(4)]
    for r in rows:
        moves=list(events(r,task))
        for y,ctx in moves:
            w=100./count[r['book']]/len(moves)
            for t,k in zip(tables,ctx):t[k][y]+=w
    return [dict(t) for t in tables]


def logp(tables,mode,event):
    y,keys=event
    base=tables[0]['*']
    p=(base[y]+.5)/(sum(base)+.5*len(base))
    def learn(idx,prior,strength):
        row=tables[idx].get(keys[idx])
        return (row[y]+strength*prior)/(sum(row)+strength) if row else prior
    if mode!='pool':
        prev=learn(1,p,6.)
        if mode=='prior':p=prev
        else:p=learn(3,.5*prev+.5*learn(2,p,5.),4.)
    return math.log(p)


def value(tables,mode,row,task):
    vals=[logp(tables,mode,e) for e in events(row,task)]
    return mean(vals) if vals else 0.


def train():
    src=load_sources()
    rows=list(unique(src))
    report=dict(rows=Counter(r['book'] for r in src),unique=Counter(r['book'] for r in rows),
         digests={b:hashlib.sha256((OUT/'books'/b/'rules.json').read_bytes()).hexdigest() for b in BOOKS+['ortiz-spanish']})
    model=dict(edition='MR09',corpus=rows)
    model['layers']={}
    for role in ['cadence','division']:
        rows=[r for r in model['corpus'] if r['purpose']==role]
        diagnostic=report[role]=dict(n=len(rows),sources=Counter(r['book'] for r in rows))
        layer=model['layers'][role]={}
        for task in TASKS:
            results={}
            for b in sorted(set(r['book'] for r in rows)):
                test=[r for r in rows if r['book']==b and len(r['values'])>1]
                exclude={tuple(r['path']) for r in test}
                train=[r for r in rows if r['book']!=b and tuple(r['path']) not in exclude]
                assert not {r['book'] for r in test}&{r['book'] for r in train}
                tables=fit(train,task)
                results[b]=dict(test=len(test),train=len(train),moves=sum(len(x['path'])+len(x['tail'])-2 for x in test),
                    loss={m:-mean(value(tables,m,r,task) for r in test) for m in MODES})
            loss={m:mean(v['loss'][m] for v in results.values()) for m in MODES}
            mode=min(loss,key=loss.get)
            diagnostic[task]=dict(held=results,mean_loss=loss,selected=mode)
            layer[task]=dict(mode=mode,tables=fit(rows,task))
    save(OUT/'rules-fit.json',report)
    save(OUT/'rules-model.json',model)
    trained.cache_clear()
    print(report['rows'],report['unique'])
    for role in model['layers']:
        for t in TASKS:print(role,report[role]['n'],t,report[role][t]['mean_loss'],report[role][t]['selected'])


@lru_cache(None)
def trained():
    return json.loads((OUT/'rules-model.json').read_text())


def score(r,mode=None):
    layer=trained()['layers'][r['purpose']]
    # The division rhythm distribution loses to shuffled durations on
    # Ganassi. Keep its fit for inspection and preserve the written values.
    active=TASKS if r['purpose']=='cadence' else ['pitch']
    return sum(value(layer[t]['tables'],mode or layer[t]['mode'],r,t) for t in active)


def step(root,staff):
    # Realize a staff step relative to a minor tonic, ascending sixth and
    # seventh under the leading tone. Upper second and third remain diatonic.
    octaves,index=divmod(staff,7)
    return root+12*octaves+[0,2,3,5,7,9,11][index]


def choices(tonic,start,span,*,register=(48,84),books=BOOKS,mode=None,purpose='cadence'):
    # Preserve the whole candidate and scale it once. Nothing is cut off
    # when a formula cannot fit the space remaining before a resolution.
    if purpose not in trained()['layers']:raise ValueError(purpose)
    possible=[]
    for r in trained()['corpus']:
        x=r['path']
        if r['purpose']!=purpose:continue
        if r['book'] not in books or x[0]!=start or len(x)<4:continue
        keys=[step(tonic,n) for n in x]
        if min(keys)<register[0] or max(keys)>register[1] or max(keys)-min(keys)>12:continue
        unit=span/sum(r['values'])
        times=[0.]+[unit*sum(r['values'][:j]) for j in range(1,len(x))]
        if min(unit*v for v in r['values'])<.067:continue
        if any(times[k]-times[j]<.151 for k,m in enumerate(keys) for j in range(k) if keys[j]==m):continue
        after=[dict(pitch=step(tonic,n),seconds=span+unit*sum(r['weights'][r['arrival']:r['arrival']+j+1]))
               for j,n in enumerate(r['tail'])]
        if any(not register[0]<=v['pitch']<=register[1] for v in after):continue
        possible.append(dict(purpose=purpose,book=r['book'],id=r['id'],pitches=keys,seconds=times,
                             score=score(r,mode),path=x,after=after))
    return sorted(possible,key=lambda x:-x['score'])


if __name__=='__main__':train()
