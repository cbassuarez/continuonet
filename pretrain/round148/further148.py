"""Original three-event leads. Vary amount while holding the rest of each request fixed."""
from pathlib import Path
import sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'round143'))
from check143 import BASS,report

def exercises():
    keys=BASS[:4]+[('F#m','F#3 G#2 A2 B2 C#3 D3 E3','#'),('Bm','B2 C#3 D3 E3 F#3 G3 A3','#')]
    for n,(key,line,mark)in enumerate(keys):
        home,ii,iii,iv,v,vi,vii=line.split()
        raised=v+':85'+mark+'3'
        families=[([home,vi,iii+':6'],[iv,ii+':6',raised,home]),
                  ([home,iv+':6',vii],[iii,iv,vii,iii,ii+':6',raised]),
                  ([home,ii+':6',iv],[vi,iv,ii+':6',raised]),
                  ([iii,vii,home],[ii+':6',iii,iv,home,raised,home])]
        for h,(lead,tail)in enumerate(families):
            sig,q,length=[('2/2',4,4),('6/4',6,6),('2/4',2,4),('4/4',4,8)][h]
            def bar(a,b):return f'{a}*{q//2} {b}*{q//2}'
            first=[lead[0]+'*'+str(q),bar(*lead[1:]),vi+':763*'+str(q)]
            ending=[bar(a,b)for a,b in zip(tail[::2],tail[1::2])]+[home+'*'+str(q)]
            for qual,t in [('V',raised),('v',v+':853')]:
                text=' | '.join(first+[t+'*'+str(length)]+ending)
                for amount in (.5,1.):
                    c=dict(report,text=text,meter=sig,key=key,closing='key',seed=433101+311*n+41*h,
                           bpm=[46,74,55,65,82,61][(h+n)%6],school=('continuo','diruta','santamaria','couperin')[(n-h)%4],
                           florid=amount)
                    yield f'{h}-{key}-{qual}-{int(100*amount)}',c,(4,5)
