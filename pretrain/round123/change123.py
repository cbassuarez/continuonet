"""Keep the return in its own statement. Give the actual conflict a chance first."""
def repeated(e,i,keep):
    s=e.sl[i]
    def same(q):
        return q.b==s.b and q.cycle==s.cycle and (keep is None or q.event<keep)
    a=b=i
    while a>0 and same(e.sl[a-1]):a-=1
    while b+1<len(e.sl) and same(e.sl[b+1]):b+=1
    if a==b:return False
    if s.d>=max(3,e.meter):return True
    return b-a>=2 and e.sl[b].t+e.sl[b].d-e.sl[a].t>=2*e.meter

def retries(p,i,f):
    """Key holds across the change retain the original priority."""
    if (0<i<len(p.log) and p.log[i-1].get('speaking')and f.get('hand')=='R'
        and f['tick']>p.bounds15[i-1] and f.get('notes')
        and all(note[0]>=p.bounds15[i-1]for note in f['notes'])):
        return (i,i-1,i-2,i-3)
    return (i-1,i,i-2,i-3)
