"""Read only the MIDI prefix before a score boundary. No post-solve labels as inputs."""
from bisect import bisect_right
from collections import defaultdict
from hashlib import sha256
import json
import keyaudit


class Memory:
    """Indexed by written bass attack. Times are integer ticks and exact tempo numerators."""

    def __init__(self, attacks, decoded):
        notes, tempo, self.ppq = decoded
        self.ticks = tuple(attacks)
        if not self.ticks or self.ticks[0]!=0 or any(a>=b for a,b in zip(self.ticks,self.ticks[1:])):
            raise ValueError('Invalid bass anchor order')
        self.clock = keyaudit.clock(tempo)
        self.by_event = defaultdict(list)
        for a,b,pitch,track in notes:
            if a<0 or b<=a or track not in (0,1,2):
                raise ValueError('Invalid physical note')
            j=bisect_right(self.ticks,a)-1
            self.by_event[j].append((a,b,pitch,track))
        for rows in self.by_event.values():
            # A hidden release must not even change the order of simultaneous keys.
            rows.sort(key=lambda n:(n[0],n[2],n[3]))

    def prefix(self, event, *, depth=16):
        """The last complete events and older sounding contacts, clipped at the cut.

        Every key reaching the cut has an unknown future. The clock stops at
        the cut too. A written change of tempo there has no effect on the past.
        """
        if type(event)!=int or not 0<=event<len(self.ticks):
            raise ValueError('Unknown target event')
        if type(depth)!=int or depth<1:
            raise ValueError('Invalid memory depth')
        start=max(0,event-depth)
        cut=self.ticks[event]
        limit=self.clock(cut)
        out=[]
        for i in range(event):
            for a,b,m,h in self.by_event.get(i,()):
                if i<start and b<cut:
                    continue
                u=min(cut,b)
                out.append([i-event,a-cut,u-cut,m,h,self.clock(a)-limit,self.clock(u)-limit])
        return dict(ppq=self.ppq,depth=depth,elapsed=event-start,contacts=out)

    def fingerprint(self, event, depth):
        value=self.prefix(event,depth=depth)
        return sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()

    def at(self, event):
        """One prior completed attack group. Do not expose any later key durations."""
        if type(event)!=int or not 0<=event<len(self.ticks)-1:
            raise ValueError('Expected a previous complete bass interval')
        a,b=self.ticks[event:event+2]
        prior=self.prefix(event+1,depth=1)
        bass=[x for x in prior['contacts'] if x[0]==-1 and x[4]==0]
        if len(bass)!=1 or bass[0][1]!=a-b:
            raise ValueError('Unverified bass interval')
        attacks=[x for x in prior['contacts'] if x[0]==-1 and x[4]==2]
        return dict(event=event,bass=bass[0][3],gate=1-bass[0][6]/bass[0][5],
                    upper=len(attacks),keys=sorted({x[3] for x in attacks}),
                    reaches=sorted(x[3] for x in prior['contacts'] if x[4]==2 and x[2]==0))
