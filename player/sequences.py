"""Recognize transposed figure groups from writing alone.

Position is diatonic. A falling fifth and its upward-fourth displacement
can belong to the same progression. A 4-3 subdivision keeps its parent.
"""
from dataclasses import dataclass
from figures import LET

@dataclass(frozen=True)
class Span:
    start:int
    stop:int                 # exclusive
    period:int
    shift:int                # diatonic steps, with octave displacement reduced
    figures:tuple
    kind:str
    def phase(self,i):
        return (i-self.start)%self.period

def token(s):
    return ('53' if s.role=='_' else s.role,tuple(sorted(1 if d==8 else d for d in s.degrees)),s.part,round(s.d,5))

def degree(s):
    return LET.index(s.bass[0])+7*int(s.bass[-1])

def recognize(sl,period_limit=6):
    """First exact transposition of a complete cell is evidence for repetition.

    One-figure cells need a third occurrence. A figure-only ostinato needs
    four marks. A line of ordinary unfigured chords without transposition
    supplies no pattern. No continuation through a ground boundary.
    """
    ts=[token(s) for s in sl];pos=[degree(s)for s in sl]
    spans=[];a=0;n=len(sl)
    while a<n:
        options=[]
        for p in range(1,min((n-a)//2,period_limit)+1):
            if sl[a+p].cycle!=sl[a].cycle:break
            motif=ts[a:a+p]
            if sl[a].part or sl[a+p].part or ts[a+p:a+2*p]!=motif:continue
            shift=(pos[a+p]-pos[a]+3)%7-3
            j=a+p
            while (j<n and sl[j].cycle==sl[a].cycle and ts[j]==ts[j-p] and
                   (pos[j]-pos[j-p]-shift)%7==0):
                j+=1
            if shift and j-a>=max(3,2*p):
                if j<n and sl[j].part:j-=sl[j].part
                if j-a>=max(3,2*p):
                    options.append(Span(a,j,p,shift,tuple(z[0]for z in motif),'transposition'))
            # Repetition of an explicit figure or alternating group can also
            # be recognized when its bass does not transpose consistently.
            # Only a transposition licenses planning beyond adjacent landings.
            if all(t[0]=='53' for t in motif):continue
            j=a+p
            while j<n and ts[j]==ts[j-p] and sl[j].cycle==sl[a].cycle:j+=1
            if j<n and sl[j].part:j-=sl[j].part
            if j-a>=max(4,2*p):
                options.append(Span(a,j,p,0,tuple(z[0]for z in motif),'figures'))
        if not options:a+=1;continue
        best=max(options,key=lambda v:(v.kind=='transposition',v.stop,-v.period))
        spans.append(best);a=best.stop
    return spans
