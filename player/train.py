"""Small conditional count models for bass motion, right-hand shape and melodic continuation."""
import math

def fam(raw):
    v={n for n,a in raw}
    if not v:return '_'
    for n in [9,7]:
        if n in v:return str(n)
    if 2 in v:return '42'
    if {4,3}<=v:return '43'
    if {6,4}<=v:return '64'
    if {6,5}<=v:return '65'
    if 6 in v:return '6'
    if 4 in v:return '4'
    return '53'

class Prior:
    def __init__(self,model):
        self.data=model
        self.counts={k:{str(a):v for a,v in c.items()} for k,c in self.data['counts'].items()}
        self.totals={k:sum(c.values()) for k,c in self.counts.items()}
    def n(self,k,i):
        return self.counts.get(k,{}).get(str(i),0)
    def transition(self,domain,ctx,step):
        p=(self.n(domain+'*',step)+1)/(self.totals[domain+'*']+48)
        k=domain+str(ctx)
        return -math.log((self.n(k,step)+40*p)/(self.totals.get(k,0)+40))
    def treble(self,role,bass,x):
        k='top'+role
        return -math.log((self.n(k,(x-bass)%12)+3)/(self.totals.get(k,0)+36))

