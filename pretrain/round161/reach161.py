"""Only introduce a simultaneous contact within the relaxed range of the previous fingers."""
from fingers15 import _overlap

def select(f,edits,hand):
    result=[]
    for change in edits:
        j,old,end=change
        first,second,third=[hand[f['times'][i],f['pitches'][i]]for i in (j-2,j-1,j)]
        if any('transfer'in x for x in (first,second,third)):continue
        if old<=third['tick']:
            cost=_overlap(third['pitch']-first['pitch'])
            if cost[first['finger']][third['finger']]!=0:continue
        result.append(change)
    return result
