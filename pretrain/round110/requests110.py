"""Find single-pass examples drawn from the live menu. Separate them from test counts."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from capture110 import *

def examples():
    groups=[('3/4',2,1,92),('4/4',2,2,90),('6/8',1.5,1.5,76),('3/2',4,2,119),('12/8',3,3,90)]
    for i in range(220):
        sig,a,b,bpm=groups[i%5]
        key,u,t,f,g,s=(('Dm','D3','F3','G2','A2','Bb2'),('Am','A2','C3','D3','E3','F3'))[(i//5)%2]
        text=f'{u}*{a} {f}*{b} | {u}*{b} {t}:6*{a} | {u}*{b} {f}*{a}'
        if (i//2)%2:text+=f' | {g}*{a} {u}*{b}'
        else:text+=f' | {s}:63*{a} {g}:85#3*{b}'
        yield dict(text=text,key=key,finish=f'{u}*{a+b:g}',meter=sig,style='air',
             seed=961100+i,instrument='harpsichord',bpm=bpm,passes=1,school=('santamaria','continuo','diruta','couperin')[i%4],
             florid=1,timing='micro',closing='key')

def select():
    run.init('110')
    import reader
    found=[]
    counts=Counter()
    for c in examples():
        p=reader.chains(**c)
        yes=[]
        counts['readings']+=1
        for r in p['voicelines']:
            t=r.get('meter110')
            counts['divided']+=int(r.get('type')=='diminution')
            if t:
                counts['votes']+=1
                if r.get('type')=='diminution'and 'withdrawn'not in t and t['was']!=t['now']:
                    yes.append(dict(**t,slot=r['slot'],keys=r['keys']))
        if yes:
            verify(p,c)
            found.append(dict(c=c,changes=yes,sha=p['round024']['sha256']))
            print(c['meter'],c['seed'],yes[0]['slot'],yes[0]['was'],yes[0]['now'],flush=True)
            if len(found)>=6 and sum(bool(z['changes'][0]['slot'])for z in found)>=2:break
        if counts['readings']%20==0:print(counts,flush=True)
    (LAB/'examples.json').write_text(json.dumps(dict(counts=counts,found=found),indent=1)+'\n')
if __name__=='__main__':select()
