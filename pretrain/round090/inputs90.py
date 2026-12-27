"""Fixed phrases, independent draws, and counterexamples for the physical hand."""
from pathlib import Path
from hashlib import sha256
import json,sys
D=Path(__file__).resolve().parent
PRE=D.parent;L=PRE.parent/'local'/D.name
TONES={
    # home, third, fourth, fifth, sixth, sign on the major third, fifth pitch class
    'F#m':('F#2','A2','B2','C#3','D3','#',1),
    'C#m':('C#3','E3','F#2','G#2','A2','#',8),
    'Bbm':('Bb2','Db3','Eb3','F3','Gb3','n',5),
    'Ebm':('Eb3','Gb3','Ab2','Bb2','Cb3','n',10),
}
METERS=[('2/4',1,1),('3/4',2,1),('4/4',2,2),('6/8',1.5,1.5)]
STYLES=['air','chaconne','passacaille','sicilienne']
SCHOOLS=['couperin','santamaria','continuo','diruta']
def cases():
    for j,(key,(u,m,f,g,a,s,pc)) in enumerate(TONES.items()):
        for k,(meter,d,e) in enumerate(METERS):
            for h,style in enumerate(STYLES):
                i=16*j+4*k+h
                r=(j+2*k+h)%4
                length=d+e
                config=dict(key=key,meter=meter,bpm=[71,89,102,94][r],style=style,florid=1,
                    school=SCHOOLS[(2*j+k+h)%4],timing='micro',closing='key',
                    instrument='organ' if (j+k+3*h)%4==1 else 'harpsichord')
                def line(notes):
                    assert len(notes)==8
                    return ' | '.join(f'{notes[t]}*{p:g} {notes[t+1]}*{q:g}'
                        for t,p,q in [(0,d,e),(2,e,d),(4,d,e),(6,e,d)])
                # A new draw at each combination. The paired qualities share it.
                for degree,mark in [('V',s),('v','')]:
                    sixth='63' if (j+k+h)%2 else '6'
                    text=line([u,m+':6',f,g,u,f,a+':'+sixth,g+':85'+mark+'3'])
                    c=dict(config,text=text,seed=901200+i,passes=(2 if r==3 else 1))
                    if r in (2,3):c['finish']=f'{u}*{length:g}'
                    yield dict(arm='sixth',id=i,cfg=c,goal=pc,degree=degree,length=length)
                # The two controls avoid all direct 6/3 approaches to the fifth.
                if (j+k+h)%2==0:
                    text=line([u,m+':6',u,f,u,f,g,u])
                    c=dict(config,text=text,seed=902200+i,passes=1)
                    yield dict(arm='carried',id=i,cfg=c,goal=None,degree=None,length=length)

def hashfile(path):return sha256(path.read_bytes()).hexdigest()
def frozen():
    body=list(cases())
    assert len(body)==160 and len({x['cfg']['seed']for x in body})==96
    return dict(plan=hashfile(D/'PLAN.md'),source=hashfile(Path(__file__)),cases=body)
def check():
    doc=json.loads((D/'inputs.json').read_bytes())
    assert doc==frozen()
    return doc['cases']
if __name__=='__main__':
    f=D/'inputs.json'
    if f.exists():check()
    else:f.write_text(json.dumps(frozen(),indent=1)+'\n')
    print(len(check()),hashfile(f))
