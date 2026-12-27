"""Four new exercise families. A pair here means a pair of thirds."""
import sys
from pathlib import Path
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'round143'))
from check143 import BASS,report

def tests():
    keys=BASS+[('F#m','F#3 G#2 A2 B2 C#3 D3 E3','#'),('Bm','B2 C#3 D3 E3 F#3 G3 A3','#')]
    # @ is the local major dominant. All four tails leave the fifth.
    routes=[('1 4 2:6 5 7 3','4 7 3 6 2:6 @'),
            ('3 6 7 1 2:6 5 1 4:6','7 3 6 4 1:6 4 2:6 @'),
            ('1 3:6 6 4 7 3 1 2:6','2:6 7 3 1 4 @'),
            ('3 4 1 6 2:6 4 7 1 5 3:6','3:6 2:6 4 7 3 1 4 @')]
    for h,(start,stop)in enumerate(routes):
        for n,(key,notes,mark)in enumerate(keys):
            scale=['']+notes.split()
            v=scale[5];major=v+':85'+mark+'3'
            def pitches(line):
                return [major if a=='@'else scale[int(a[0])]+a[1:]for a in line.split()]
            lead,tail=map(pitches,(start,stop))
            j=len(lead)+1
            for b in range(3):
                sig,q=[('3/4',3),('4/4',4),('3/2',6),('6/4',6),('2/2',4),('6/8',3)][(2*h+n+b)%6]
                def bars(seq):
                    return [f'{a}*{q/2:g} {b}*{q/2:g}'for a,b in zip(seq[::2],seq[1::2],strict=True)]
                at=457700+600*h+17*n+3*b
                for degree,land in [('V',major),('v',v+':853')]:
                    text=' | '.join(bars(lead)+[scale[6]+':763*'+str(q),land+'*'+str(q*(1+int(b!=1)))]
                        +bars(tail)+[scale[1]+'*'+str(q)])
                    c=dict(report,text=text,meter=sig,key=key,style='air',closing='key',
                        seed=at,bpm=[58,69,43,78][(h+2*n+b)%4],
                        school=('diruta','santamaria','couperin','continuo')[(h+n+b)%4],
                        florid=(.25,.75,1.)[b])
                    yield f'{h}-{n}-{b}-{degree}',c,(j,j+1)
