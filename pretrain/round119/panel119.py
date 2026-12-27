"""Exercise the shared dance reader on matching requests and untouched controls."""
from pathlib import Path
from collections import Counter
from hashlib import sha256
import sys,json,gzip
from unittest.mock import patch
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path[:0]=[str(D.parent/'round104'),str(D.parent/'round097')]
from panel104 import verify,run,save,reading,continued
from compare97 import inspect,compare

def examples():
    for k,t,sig,pulse in [('Dm','D3 G2 A2:# D3 F3 Bb2 G2 A2:#','3/4',73),
                            ('G','G2 D3 C3 B2:6 E3 B2 C3 D3','3/2',108),
                            ('Am','A2 C3 D3 G2 C3 F3 D3 E3:#','6/8',56),
                            ('F','F3 D3 G2 C3 A2 Bb2 G2 C3','12/8',50)]:
        a,b={'3/4':(2,1),'3/2':(4,2),'6/8':(1.5,1.5),'12/8':(3,3)}[sig]
        words=t.split()
        text=' | '.join(f'{x}*{a:g} {y}*{b:g}'for x,y in zip(words[::2],words[1::2]))
        for j in range(12):
            c=dict(key=k,text=text,meter=sig,school=('couperin','diruta','continuo')[j%3],
                passes=1,bpm=pulse+j%3*4,florid=[.75,1.,.5][(j//2)%3],seed=819800+j,
                instrument='harpsichord',timing='micro',closing='key')
            prefix=k+str(j)
            for label in (('air','chaconne','passacaille')if sig[0]=='3'else('air','sicilienne')):
                yield prefix+'-'+label,dict(c,style=label)

def detail(p,c):
    import keyaudit,reader
    s=verify(p,c)
    ns,tempo,_=keyaudit.decode(reader.verified24(p))
    clock=keyaudit.clock(tempo)
    on={(a,m):b for a,b,m,h in ns if h==2}
    first=[(a,b,m,h)for a,b,m,h in ns if h!=2]
    marks=[];motions=[];routes=[]
    for j,(slot,line)in enumerate(zip(p['structure'],p['voicelines'],strict=True)):
        high=round(960*(slot['t']+slot['d']))
        if 'line119'in line:routes.append((j,line.get('type')))
        if 'touch119'in line:
            r=line['touch119'];m=r['key']
            held=any(a<high<b and k==m for (a,k),b in on.items())
            struck=any(high<=a<high+320 and k==m for a,k in on)
            motions.append((j,m,int(r['offer']==high),int(held),int(struck)))
        mark=line.get('dance119')
        if not mark:continue
        assert not any(key in line for key in ('flow54','inside107','open_passage'))
        for m,a,out,x,u in mark['keys']:
            assert (x,m)in on and (a,m)in on and on[a,m]<=out and (clock(x)-clock(on[a,m]))>=49*960000
            assert m%12 in slot['pcs']and x<high and x>round(slot['t']*960)
        marks.append([j,mark['family'],mark['gain'],mark['keys']])
    return dict(midi=s['midi'],marks=marks,touch=motions,lines=routes,
        lower=sha256(str(first).encode()).hexdigest(),clock=s['clock'],contacts=len(ns),
        figures=s['signature'],n=len(p['bass']),cadence=[(q['kind'],q['arrival'])for q in p['cadential']['cadences']])

def gather(v,mode):
    spec=run.init(v)
    import reader
    def collect():
        out={}
        for k,c in examples():
            if c['style']=='air' and mode=='uniform':continue
            try:p=reader.chains(**c)
            except ValueError as exc:out[k]=dict(failed=str(exc)[:189]);continue
            out[k]=detail(p,c)
            if len(out)%20==0:print(v,mode,len(out),flush=True)
        return out
    if mode=='uniform':
        from r119 import dance119 as d
        flat={m:{kind:[[[1]*len(row)for row in part]for part in head]for kind,head in data.items()}
              for m,data in d.tables().items()}
        with patch.object(d,'tables',lambda:flat):out=collect()
    else:out=collect()
    save(L/(v+'-'+mode+'.json'),dict(checkpoint=spec['checkpoint'],cases=out))
    print('fails',[k for k,r in out.items()if'failed'in r])

if __name__=='__main__':gather(*sys.argv[1:])
