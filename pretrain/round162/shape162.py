"""Relative upper movements, known before the two adjacent intervals are divided."""
NAMES=('one','distance','sum','out','back','direction','turned','peak','return','stepLeap','both',
       'thirdFourth','wide','apex','inside','nextTurn','pastTurn','priorSkip','afterSkip')
def geometry(seq,i):
    # First attack, interior attack i, departure. No duration or hidden label.
    l,m,h=seq[i-1:i+2]
    a=m-l;b=h-m
    u,v=abs(a),abs(b)
    if not(1<=u<=9 and 1<=v<=9 and max(l,m,h)-min(l,m,h)<=12):return
    change=a*b<0
    left=1 if a>0 else -1
    right=1 if b>0 else -1
    leap=int(v>=3)-int(u>=3)
    prev=l-seq[i-2]if i>=2 else 0
    post=seq[i+2]-h if i+2<len(seq)else 0
    inner=bool(i>=2 and i+2<len(seq))
    return [1,(v-u)/5,(u+v-6)/8,left,right,(b-a)/10,int(change),int(a>0>b),
            int(l==h),leap,int(min(u,v)>=3),int(v in (3,4))-int(u in (3,4)),
            int(v>=6)-int(u>=6),int(a>0>b)*(v-u)/5,int(inner),
            int(inner and b*post<0),int(inner and a*prev<0),
            int(inner and 3<=abs(prev)<=9),int(inner and 3<=abs(post)<=9)]
