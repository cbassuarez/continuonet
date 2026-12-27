"""Two separated returns in a doubled arch. Keep its exact harmonic rhythm."""
from math import exp
from collections import Counter

def paired(seq,a,b):
    keys=sorted(set(seq[a:b]))
    if len(keys)!=3 or keys[2]-keys[0]!=12:return
    l,m,h=keys
    if not all((x==m)!=(y==m)for x,y in zip(seq[a-2:b+1],seq[a-1:b+2])):return
    # Exchange two or three complete pairs of outer fingers. By returning
    # at the opposite end the passage recovers its side of the keyboard.
    for size in (8,12):
        for j in range(a,b-size+2):
            if seq[j]==m or j+size-2>=b:continue
            phrase=seq[a-4:b+4]
            for k in range(j,j+size,2):
                phrase[k-a+4]=l+h-seq[k]
            starts=[k for k in range(len(phrase)-4)if len(set(phrase[k:k+5]))==2]
            if len(starts)!=2 or starts[1]-starts[0]<8:continue
            if any(len(set(phrase[k:k+6]))<3 for k in range(len(phrase)-5)):continue
            reply=phrase[4:-4]
            if Counter(reply)!=Counter(seq[a:b]):continue
            if any(x%12!=y%12 for x,y in zip(seq[a:b],reply)):continue
            yield reply,j,j+size

def arch(seq,a,b,forecast):
    from r155.move155 import weight
    for reply,i,j in paired(seq,a,b):
        motion=seq[:a]+reply+seq[b:b+3]
        score=weight(motion,(i,i+1,j,j+1),forecast)
        yield reply,exp(.38*score)

def attempts(piece,minimum):
    """If feedback displaced the following hand, offer just one position."""
    lengths=[(v['flow54']['times'][-1]-v['flow54']['times'][0],j)for j,v in enumerate(piece['voicelines'])
        if v.get('flow54') and len(v['flow54']['times'])>=minimum]
    return [None,max(lengths)[1]]if len(lengths)>1 else [None]
