"""Identify internal intervals that can answer an already placed return."""
def unit(a,b):
    return abs(a-b)in (1,2)

def shapes(row):
    keys=row.get('keys',());n=len(keys);fork=row.get('fork')
    if fork:
        if (n>=5 and row['family']in ('tremblement','shake') and fork['prefix']==n and
            fork['chosen']=='space' and 'back'in fork['names']and keys[-1]==keys[-3] and
            keys[-2]==keys[-4] and unit(keys[-1],keys[-2])):
            yield 'shake',n-3,n-2,None
        return
    if row.get('type',row.get('kind'))not in ('diminution','line','lower','upper','trill','turn'):return
    for j in range(0,n-3):
        a,b,c,d=keys[j:j+4]
        if a==c and b==d and unit(a,b):
            yield 'repeat',j,j+1,None
            if j and keys[j-1]==b:yield 'repeat',j+1,j+2,None
        if j+4>=n:continue
        if (a==keys[j+4] and b==d and unit(a,b)and unit(b,c) and
            (c-b)*(b-a)>0):
            yield 'arch',j,j+3,j+2
            yield 'arch',j,j+1,j+2
    if n==3 and keys[0]==keys[2] and unit(keys[0],keys[1]):
        yield 'echo',0,1,None
