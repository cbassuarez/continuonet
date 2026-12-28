from run import *
from itertools import combinations,combinations_with_replacement
def watch(sl,*args,**kw):
    z=grip(sl,*args,**kw)
    us,vs,ws=args[3][0][2:5]
    a,b,c=sl[2:5]
    for keys in [(4,4,5),(4,5,5),(4,1,1),(4,1,5)]:
        target=sorted(b.degrees[k] for k in keys)
        for style in ['distinct','repeat']:
            good=[]
            for v in combinations_with_replacement(range(49,85),3):
                if v[2]-v[0]>12 or max(v[2]-v[1],v[1]-v[0])>9:continue
                if sorted(m%12 for m in v)!=target or (style=='distinct')!=(len(set(v))==3):continue
                for u in us:
                    for w in ws:
                        cp=voices.audit([a,b,c],[u,v,w])
                        if cp['parallels'] or cp['unprepared'] or cp['required_motion'][0][-1] is None:continue
                        j=cp['required_motion'][0][-1]
                        if u[j]!=v[j]:continue
                        good.append((u,v,w))
            print(keys,style,len(good),good[:1])
    raise KeyboardInterrupt
with patch.object(decisions,'grip_path',watch):
    try:reader.chains(**config(('example','C','3/4','D3*1 F3*2 | A2:65*3 | G2:4-3*3 | E3*2 B2:6*1'),76917))
    except KeyboardInterrupt:pass
