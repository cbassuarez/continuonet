"""Keep sectional repairs finite, giving the chosen phrase and its ending a chance."""
def options(roll,close,attempts,number):
    if not roll or 'runs106'not in roll:return attempts
    free=dict(roll,bridge=None)
    free.pop('bridgeAt106',None)
    first=roll['event']
    # An alternate hand with the full written guide, with one finger free to leave.
    safe=dict(free,anchor64=first,rest69=True,dry66=first,direct107=True,
        limit65=[(j,1)for a,b in free['runs106']for j in range(a,b)])
    proposed=[(roll,close)]
    if close:proposed.append((roll,None))
    if free!=roll:proposed.append((free,None))
    proposed.append((dict(safe,connected=True),None))
    if roll['mode']=='wave':proposed.append((dict(free,compact=True,direct107=True),None))
    if number>1 and len(proposed)>3:proposed=proposed[:2]+[(safe,None)]
    return proposed+[(f,z)for f,z in attempts if not f]
