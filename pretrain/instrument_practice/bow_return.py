"""Remember the issued viol, independently of R106's proposed keyboard statement."""
from collections import defaultdict
from math import log2

from hands import SCALE_MM, TUNINGS, _cents, fret_mm, hand_release, positions


def answer(rows):
    """Prefer an established, sustained accent over a lone short attack."""
    mass = defaultdict(float)
    length = defaultdict(float)
    if any(r['echo'] for r in rows):
        return None
    for row in rows:
        if row['protected']:
            continue
        bar = row['bar']
        mass[bar] += row['span'] * row['dynamic']
        length[bar] += row['span']
    eligible = [bar for bar in mass if mass[bar] >= length[bar] and length[bar] >= .7]
    return max(eligible,key=lambda bar: (mass[bar]/length[bar],length[bar]),default=None)


def alternative(grip, prev, earlier, k, span, elapsed, direct):
    """Stay on a string for a familiar turn, without starting a new hand position."""
    if (len(grip)!=1 or len(prev)!=1 or min(span,elapsed)<.20 or k<1 or k+1>=len(earlier)):
        return grip
    before,here,after=earlier[k-1:k+2]
    if any(r['protected'] or len(r['shape'])!=1 for r in (before,here,after)):
        return grip
    course=prev[0][0]
    if (before['shape'][0][0]!=course or after['shape'][0][0]!=course or
        here['shape'][0][0]==course or grip[0][0]==course):
        return grip
    if max(prev[0][1],after['shape'][0][1])>4:
        return grip
    key=here['key']
    alt=next((((c,f),) for c,f in positions('viol',key) if c==course and 1<=f<=4),None)
    if not alt or not all((key,c) in direct for c,f in (grip[0],alt[0])):
        return grip
    # The shared fret can place a unison differently. Compare real interval ratios.
    def ratio(shape):
        c,f=shape[0]
        # open courses are in the keyboard temperament
        return _cents(TUNINGS['viol'][c-1])-1200*log2(1-fret_mm('viol',f)/SCALE_MM['viol'])
    if abs(ratio(grip)-ratio(alt))>.5:
        return grip
    nxt=tuple(map(tuple,after['shape']))
    def move(shape):
        return hand_release('viol',prev,shape)+hand_release('viol',shape,nxt)
    return alt if move(alt)<=move(grip)+1.e-9 else grip


class Returns:
    def __init__(self, sections, prior, index):
        self.starts={row['first']:row for row in sections}
        self.archive=dict(prior)
        self.index=index
        self.section=None
        self.issued=[]

    def finish(self):
        if self.section:
            self.archive[self.section['label']]=self.issued
        return self.archive

    def begin(self, event):
        if event not in self.starts:
            return
        self.finish()
        self.section=self.starts[event]
        self.last=self.archive.get(self.section['label'],[])
        self.echo=answer(self.last)
        self.bar=-1
        self.issued=[]
        self.section['bowReturn']=dict(previous=len(self.last),answerBar=self.echo,
                                       changedCourse=0,overFingerboard=0,answered=0)

    def plan(self, grip, prev, s, at_end, span, elapsed, protected):
        if self.section is None:
            return grip,False
        if self.bar<0 or s.beat==0:
            self.bar+=1
        k=len(self.issued)
        if not self.last or protected or k>=len(self.last) or self.last[k]['key']!=s.b:
            return grip,False
        # Compare the actual written register, not an octave displaced by the planner.
        if (s.b!=TUNINGS['viol'][grip[0][0]-1]+grip[0][1] or
                self.last[k]['bar']!=self.bar or at_end):
            return grip,False
        candidate=alternative(grip,prev,self.last,k,span,elapsed,self.index['direct'])
        receipt=self.section['bowReturn']
        receipt['changedCourse']+=int(candidate!=grip)
        echo=self.bar==self.echo and not self.last[k]['protected']
        receipt['answered']+=int(echo)
        return candidate,echo

    def commit(self, group, info, grip, key, span, echo, protected):
        if self.section is None:
            return
        # Keep single and double stops on one bow plane. A second course with
        # no corresponding stroke keeps the entire gesture ordinary.
        dynamic=info['strokes'][0]['dynamic']
        use=echo and span>=.32 and all(
            ((tag>>4)&3)<2 and (m,(tag>>1)&7,(tag>>4)&3) in self.index['tasto']
            for m,on,off,tag in group)
        if use:
            for note in group:
                note[3] |= 256
            self.section['bowReturn']['overFingerboard']+=len(group)
        info.update(echo=echo,overFingerboard=use)
        self.issued.append(dict(key=key,shape=grip,bar=self.bar,span=span,
                                dynamic=dynamic,echo=echo,protected=protected))
