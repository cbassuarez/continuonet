"""Compare complete decoded schedules over repeated, moving and isolated long values."""
from pathlib import Path
from collections import Counter
from statistics import median
from hashlib import sha256
import sys,json
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path[:0]=[str(D.parent/'round117'),str(D)]
from pedals117 import report,run,reading,verify,continued,adapter,save
moving=dict(report,key='C',bpm=46,text='C3*4 | G2:6*2 A2*2 | F3:53*8 | D3:6*4 | G2:7*2 C3*2 | A2*4 | G2:4-3*4 | C3*4')
dominant=dict(report,key='C',bpm=56,seed=51071,text='C3*1 E3*1 F3*1 D3*1 | G2*16 | C3*1 A2*1 G2*1 C3*1')
seeds=(71111,71107,71128,42017)

def requests():
    for tag,trial,window in [('pedal',report,(0,5)),('single',moving,(3,4))]:
        for seed in seeds:
            for n in (50,75,100):
                yield f'{tag}-{seed}-{n}',dict(trial,seed=seed,florid=n/100),window
    for n in (0,25,50,100):
        for organ in (0,1):
            yield f'long-{n}-{organ}',dict(dominant,florid=n/100,instrument='organ'if organ else'harpsichord'),(4,5)
    for n in (0,25):
        yield f'light-{n}',dict(report,florid=n/100),(0,5)
    for n,t in enumerate(['D3*1 A2*1 B2*1 G2*1 | E3*1 A2*1 A2*1 D3*1',
                         'D3*2 G2*2 | B2*2 E3*2 | A2*2 D3*2']):
        yield 'quick-'+str(n),dict(report,text=t,key='D',bpm=[78,151][n],florid=1.),(0,5)
    for name,extra in [('all',dict(light=list(range(20)))),('some',dict(rh_options=dict(omit=[1,2,4])))]:
        yield 'omit-'+name,dict(report,florid=1.,**extra),(0,5)

def measure(p,c,window):
    import reader,keyaudit
    proof=verify(p,c)
    raw=reader.verified24(p)
    ns,tempo,ppq=keyaudit.decode(raw)
    time=keyaudit.clock(tempo)
    def sec(t):return time(t)/960000000
    def at(j):return round(960*(p['bass'][j][1]if j<len(p['bass'])else p['length']))
    lo,hi=window
    x,y=at(lo),at(hi)
    first,end=sec(x),sec(y)
    keys={(a,m):b for a,b,m,h in ns if h==2}
    played=sorted((a,b,m)for (a,m),b in keys.items()if x<=a<y)
    times=[first,*[sec(a)for a,b,m in played],end]
    groups=[]
    for a,b,m in played:
        if not groups or sec(a)-groups[-1][0]>.060:groups.append([sec(a),[]])
        groups[-1][1].append(m)
    # A response with a fresh chord is not a run of several single contacts.
    runs=[];single=[];longest=0
    for t,ms in groups:
        if single and (t-single[-1][0]>.45 or len(ms)!=1 or ms[0]==single[-1][1]):
            runs.append(single);single=[]
        if len(ms)==1:single.append((t,ms[0]))
    if single:runs.append(single)
    turns=triples=0
    for r in runs:
        for (_,a),(_,b),(_,d)in zip(r,r[1:],r[2:]):
            triples+=1;turns+=a==d
        if len({m for t,m in r})>=3:longest=max(longest,len(r))
    prior=first;holes=[]
    for a,b,m in sorted((a,b,m)for (a,m),b in keys.items()if a<y and b>x):
        if sec(a)>prior:holes.append(sec(a)-prior)
        prior=max(prior,sec(b))
    holes.append(max(0.,end-prior))
    marks=[];sounded=0
    for i,(s,line)in enumerate(zip(p['structure'],p['voicelines'],strict=True)):
        if not line.get('open_passage'):continue
        assert i not in p['round024']['omit']and i not in p['round024']['allocation']['fixed']
        assert line.get('type')=='diminution' and len(line['keys'])>=4
        hits=[(t,m)for t,m in zip(line['onsets'][1:],line['keys'][1:],strict=True)if(t,m)in keys]
        if len(hits)!=len(line['keys'])-1:raise AssertionError((i,len(hits),line))
        if lo<=s['event']<hi:sounded+=len(hits)
        marks.append((i,s['event'],len(hits),line['rank']))
    drop=proof['turns']
    bass=[(a,m,h)for a,b,m,h in ns if h!=2]
    def fp(o):return sha256(str(o).encode()).hexdigest()
    return dict(midi=proof['midi'],contacts=proof['contacts'],cadence=[(q['kind'],q['arrival'])for q in p['cadential']['cadences']],
        written=proof['signature'],lower=fp(bass),right=fp(played),otherHand=len(drop),marks=marks,taps=sounded,
        total=len(played),groups=len(groups),bars=[sum(at(j)<=a<at(j+1)for a,b,m in played)for j in range(lo,hi)],
        gap=round(max(b-a for a,b in zip(times,times[1:])),5),hole=round(max(holes),5),silence=round(sum(holes),5),
        longest=longest,triples=triples,turns=turns,duration=round(end-first,5),
        changes=p['round024']['allocation']['added'],floor=[m for m,t,d,f in p['bass']])

def capture(v):
    spec=run.init(v)
    import reader
    out={}
    for k,c,window in requests():
        try:p=reader.chains(**c)
        except ValueError as e:
            out[k]=dict(failed=str(e)[:144])
            print(k,'failed',str(e)[:151],flush=True)
        else:
            row=out[k]=measure(p,c,window)
            print(k,row['total'],row['gap'],row['longest'],row['bars'],flush=True)
    save(L/(v+'-panel.json'),dict(checkpoint=spec['checkpoint'],cases=out))
if __name__=='__main__':capture(sys.argv[1])
