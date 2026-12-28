"""Find and replay titled listening examples with the site's six-digit character range."""
from pathlib import Path
from hashlib import sha256
import json,sys
D=Path(__file__).resolve().parent
P=D.parent
L=P.parent/'local'/D.name
sys.path[:0]=[str(D),str(P/'round104')]
from panel104 import reading,save,run

# Only short original bass exercises. No source-performance targets.
BANK=[
 ('ornament','Cm','3/4','chaconne',68,'C3:53*3 | F3*3 | Eb3:6*3 | Ab2*3 | D3:6*3 | F3*3 | G2:n3*3 | C3*3'),
 ('quiet','F','3/2','passacaille',91,'F3*6 | D3*6 | Bb2*6 | C3*6 | G2*6 | A2:6*6 | C3*6 | F2*6'),
 ('fifth','Dm','3/4','chaconne',104,'D3*3 | F2*3 | Bb2*3 | G2*3 | A2:#3*3 | D3*3'),
 ('pulse','Gm','3/4','chaconne',115,'G2*3 | C3*3 | A2:6*3 | D3:#3*3 | G3*3 | F3*3 | Eb3*3 | A2:6*3 | D3:#3*3 | G2*3'),
 ('measure','F','3/4','passacaille',104,'F2*3 | D3*3 | Bb2*3 | G2*3 | C3*3 | D3*3 | Bb2*3 | A2:6*3 | C3*3 | F2*3'),
 ('inside','Bb','3/4','chaconne',110,'Bb2*3 | Eb3*3 | C3*3 | G2*3 | A2:6*3 | Bb2*3 | D3:6*3 | Eb3*3 | F3*3 | Bb2*3'),
 ('held','F','3/4','air',76,'F2*3 | D3:65*3 | C3:54-53*3 | G2*3 | C3*3 | F2*3')]

def score(j,k):
    name,key,meter,style,bpm,text=BANK[j]
    pace=j in (3,4,5)
    return dict(key=key,text=text,meter=meter,bpm=(93,107,116,128)[k%4]if pace else bpm,style=style,
        timing='inegal'if not pace or k%2 else 'micro',school='couperin',
        instrument='organ'if name=='held'else'harpsichord',passes=1,florid=(.75,1,1,.75)[k%4]if pace else 1.,
        closing='key',seed=781000+128*j+k)

def one(c):
    import reader,keyaudit,substitution15,record
    p=reader.chains(**c);tr=p['round024']
    notes,tempo,ppq=keyaudit.decode(reader.verified24(p))
    assert ppq==960 and p['seed']==c['seed']
    assert keyaudit.scan(notes,tempo,ppq)['passed']and substitution15.verify(notes,tempo,ppq,p['fingering']['assignments'])
    sec=record.clock(p)[1]
    allnotes=reading(p)
    rows=[]
    for i,(s,v)in enumerate(zip(p['structure'],p['voicelines'],strict=True)):
        a=round(s['t']*960);b=round((s['t']+s['d'])*960)
        rows.append(dict(i=i,event=s['event'],voice=s['voicing'],base=s['b'],role=s['role'],
            start=sec(a/960),end=sec(b/960),pitch=s['pcs'],
            played=[(x-a,y-a,m)for x,y,m,h in notes if h==2 and x<b and y>a],
            gesture=v.get('couple170'),response=v.get('bar169')))
    return dict(midi=tr['sha256'],rows=rows),p,dict(allnotes,rounds=1)

def search(v):
    spec=run.init(v)
    import reader
    group={}
    for j,(name,*_)in enumerate(BANK):
        if (j==2)!=(v=='167'):continue
        items=[];group[name]=items
        for k in range(64 if 3<=j<=5 else 24):
            c=score(j,k)
            try:summary,p,t=one(c)
            except reader.NoReading:continue
            for item in summary['rows']:
                if j<2 and not item['gesture']:continue
                if j==2 and not (item['i']==1 and any(m%12==2 for m in item['voice'])
                     and not any(m%12==0 for x,y,m in item['played'])):continue
                if 3<=j<=5 and not item['response']:continue
                if j==6 and (item['i']!=2 or len(set(item['voice']))!=2):continue
                items.append(dict(trial=k,seed=c['seed'],slot=item))
                print(name,k,item['i'],item['voice'],item['gesture']or item['response']or '',flush=True)
            if len(items)>=5 or (j==6 and items):break
        save(L/('screen-'+v+'.json'),dict(checkpoint=spec['checkpoint'],items=group))

if __name__=='__main__':search(sys.argv[1])
