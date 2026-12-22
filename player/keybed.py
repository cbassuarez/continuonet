"""Streaming keyboard. Times used for comparisons are integer microseconds × PPQ."""
from collections import Counter
from heapq import heapify, heappush,heappop
from history import observe
P=960
MS=1000*P
def tick(q):return round(q*P)

class Bed:
    def __init__(self):
        self.notes=[];self.keys={};self.groups=[];self.time=0;self.count=Counter()
        self.stop=0

    def begin(self,e,k,mpb):
        self.k=k;self.e=e;self.mpb=int(mpb)
        self.start=tick(e['on'])
        if self.start!=self.stop:raise ValueError('Non-contiguous score')
        self.stop=tick(e['on']+e['d'])
        self.sounding=[n for n in self.keys.values() if n['hand']=='R' and n['u']==self.start]
        self.first=len(self.notes)

    def sec(self,x):return x*self.mpb/(1000000*P)
    def ticks(self,seconds):return round(seconds*1000000*P/self.mpb)
    def abs(self,x):return self.time+(x-self.start)*self.mpb
    def down(self,m,t):return m in self.keys and self.keys[m]['u']==t and self.keys[m]['hand']=='R'

    def extend(self,m,t,u):
        assert self.down(m,t)
        n=self.keys[m]
        n.update(u=u,off=self.abs(u),through=self.k)
        self.count['common_tone']+=1

    def commit(self,events,i,end):
        # Each tuple: absolute start/stop tick, MIDI, hand, source, obligatory.
        # Requeue any delayed key so even reordered fingers obey the same tests.
        queue=list(events);heapify(queue)
        while queue:
            a,b,m,hand,kind,must=heappop(queue)
            old=self.keys.get(m)
            clock=self.abs(a)
            if old is not None:
                ready=max(old['onset']+146*MS,old['off']+49*MS)
                if ready>clock:
                    if kind=='bass':raise ValueError(('Written bass too fast to re-key',self.k,m))
                    delay=(ready-clock+self.mpb-1)//self.mpb
                    self.count['delay']+=1
                    heappush(queue,(a+delay,b,m,hand,kind,must))
                    continue
            if a+max(2,self.ticks(.023))>b:
                if not must:self.count['omit']+=1;continue
                b=end
                if a+max(2,self.ticks(.018))>end:
                    raise ValueError(('No time for required key',self.k,m,kind))
            if hand=='R':
                groups=self.groups
                new=not groups or clock-groups[-1][0]>60*MS
                if not new and len(groups)>1:
                    t,p=groups[-2];s,q=groups[-1]
                    if s-t<=500*MS and m in p and p&q:
                        a=self.start+(s+60*MS-self.time)//self.mpb+1
                        heappush(queue,(a,b,m,hand,kind,must))
                        self.count['separate']+=1
                        continue
                if new:groups.append((clock,set()))
                groups[-1][1].add(m)
            n=dict(m=int(m),a=a,u=b,hand=hand,kind=kind,bass=int(kind=='bass'),i=i,event=self.k,
                   onset=clock,off=self.abs(b))
            self.keys[m]=n;self.notes.append(n)

    def finish(self):
        ns=self.sounding+[n for n in self.notes[self.first:] if n['hand']=='R']
        d=self.stop-self.start
        w=[[n['m']-self.e['b'],(n['a']-self.start)/d,min(1.,(n['u']-self.start)/d),
            int(n['a']<self.start)] for n in ns if n['u']>self.start]
        self.time=self.abs(self.stop)
        return observe(w)

    def actions(self):
        return [dict(m=n['m'],on=n['a']/P,end=n['u']/P,hand=n['hand'],kind=n['kind'],
            bass=n['bass'],i=n['i'],event=n['event'],through=n.get('through',n['event'])) for n in self.notes]
