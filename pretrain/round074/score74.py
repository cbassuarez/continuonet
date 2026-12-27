"""Edition reader for independent keyboard and vocal-continuo studies.

All ticks are integers at a common resolution for the entire edition.
Unequal parts, ambiguous ties and indeterminate timing are explicit failures.
Do not unfold repeats or infer a hand from a voice number.
"""
from dataclasses import dataclass,field
from pathlib import Path
from math import lcm
import sys,xml.etree.ElementTree as ET
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from cache74 import read
NATURAL=(0,2,4,5,7,9,11)
def pitch(n):
    p=n.find('pitch')
    if p is None:raise ValueError('unpitched')
    step='CDEFGAB'.index(p.findtext('step'))
    o=int(p.findtext('octave'))+1
    a=int(p.findtext('alter','0'))
    m=12*o+NATURAL[step]+a
    if not -2<=a<=2 or not 0<=m<=127:raise ValueError('accidental')
    return m,7*o+step

@dataclass(slots=True)
class Press:
    on:int
    off:int
    m:int
    d:int
    staff:int
    voice:str
    bar:int
    flags:list=field(default_factory=list)
    tied:int=0
    lyric:str=''
    def compact(self):
        return [self.on,self.off,self.m,self.d,self.staff,self.voice,self.bar,self.flags,self.tied,self.lyric]

@dataclass(slots=True)
class Bar:
    at:int
    end:int
    n:int
    d:int
    key:int|None
    label:str
    repeat:list
    short:int
    def compact(self):return [self.at,self.end,self.n,self.d,self.key,self.label,self.repeat,self.short]

@dataclass(slots=True)
class Part:
    keys:list
    bars:list
    signs:list
    grace:list
    def compact(self):
        return dict(keys=[k.compact()for k in self.keys],bars=[b.compact()for b in self.bars],signs=self.signs,grace=self.grace)
    @classmethod
    def unpack(cls,item):
        return cls([Press(*r)for r in item['keys']],[Bar(*r)for r in item['bars']],item['signs'],item['grace'])

def flags(x):
    out=[v.tag for v in x.findall('notations/ornaments/*') if v.tag not in ('accidental-mark','other-ornament')]
    out.extend(v.tag for v in x.findall('notations/articulations/*'))
    out.extend('shake:'+str(v.get('type'))for v in x.findall('notations/ornaments/wavy-line'))
    for name in ('fermata','non-arpeggiate','glissando'):
        if x.find('notations/'+name)is not None:out.append(name)
    for r in x.findall('notations/arpeggiate'):
        out.append('spread:'+r.get('direction','unspecified'))
    if x.get('print-object')=='no':out.append('hidden')
    if x.find('cue')is not None:out.append('cue')
    return sorted(set(out))

def figures(x):
    return [''.join(q.findtext(f)or''for f in ('prefix','figure-number','suffix'))for q in x.findall('figure')]

def part(p,Q,collect_text):
    bars=[];notes=[];grace=[];words=[];open_ties={}
    key=None;num=den=div=0;when=0
    for i,bar in enumerate(p.findall('measure')):
        high=0;t=0;anchor=None
        cuts=[]
        def ticks(raw):
            if not div or Q%div:raise ValueError('divisions')
            return int(raw)*(Q//div)
        for x in bar:
            tag=x.tag
            if tag=='attributes':
                if x.find('transpose')is not None:raise ValueError('transpose')
                if x.find('divisions')is not None:
                    div=int(x.findtext('divisions'))
                    if div<=0 or Q%div:raise ValueError('divisions')
                if x.find('time')is not None:
                    if len(x.findall('time'))>1 or t!=0:raise ValueError('mixed time')
                    num=int(x.findtext('time/beats')or'0');den=int(x.findtext('time/beat-type')or'0')
                    if num<1 or den<1 or 4*Q%den:raise ValueError('meter')
                if x.find('key')is not None:
                    f={v.text for v in x.findall('key/fifths')}
                    if t or len(f)!=1:raise ValueError('key change')
                    key=int(f.pop())
            elif tag=='barline':
                cuts.extend('repeat:'+u.get('direction','') for u in x.findall('repeat'))
                cuts.extend('ending:'+u.get('type','') for u in x.findall('ending'))
                if x.findtext('bar-style')in ('light-heavy','light-light','heavy-light'):
                    cuts.append(x.findtext('bar-style'))
            elif tag in ('backup','forward'):
                amount=ticks(x.findtext('duration'))
                if amount<0:raise ValueError('duration')
                if not amount:continue  # exporter emitted a zero-length cursor move
                t+=amount if tag=='forward'else -amount
                if t<0:raise ValueError('negative time')
                high=max(high,t);anchor=None
            elif collect_text and tag=='direction':
                staff=int(x.findtext('staff')or'1')
                off=ticks(x.findtext('offset','0'))
                for v in x.findall('direction-type/words'):
                    if v.text and v.text.strip():words.append([when+t+off,i,staff,'words',v.text.strip()[:140]])
            elif collect_text and tag=='figured-bass':
                words.append([when+t,i,0,'figure',figures(x),ticks(x.findtext('duration','0'))])
            elif tag=='note':
                staff=int(x.findtext('staff')or'1');v=x.findtext('voice')or'1'
                if x.find('grace')is not None:
                    if x.find('pitch')is not None:
                        m,d=pitch(x)
                        grace.append([when+t,i,staff,v,m,d,x.find('grace').get('slash','')])
                    anchor=None
                    continue
                dur=ticks(x.findtext('duration'))
                if dur<=0:raise ValueError('duration')
                chord=x.find('chord')is not None
                if chord:
                    if anchor is None:raise ValueError('chord')
                    at=anchor
                else:
                    at=anchor=t
                    t+=dur
                high=max(high,at+dur)
                if x.find('rest')is not None:continue
                m,d=pitch(x)
                start=when+at;end=start+dur
                tie={u.get('type')for u in x.findall('tie')}
                shape={u.get('type')for u in x.findall('notations/tied')}-{'let-ring','continue'}
                if not tie:tie=shape
                elif shape and shape!=tie:raise ValueError('tie conflict')
                if tie-{'stop','start'}:raise ValueError('tie form')
                label=x.findtext('lyric/syllabic','')
                # Retain the syllable boundary and punctuation, never the words of a vocal part.
                lyrics=[z.text for z in x.findall('lyric/text')if z.text]
                if lyrics and (not label or any(y.rstrip()[-1:] in ('.','!','?',':',';') for y in lyrics)):
                    label=(label or 'text')+('!'if any(y.rstrip()[-1:] in ('.','!','?',':',';')for y in lyrics)else'')
                if collect_text and lyrics:
                    for y in lyrics:words.append([start,i,staff,'lyric',y.strip()[:90]])
                labels=flags(x)
                notes.append((Press(start,end,m,d,staff,v,i,labels,0,label),tie))
        if not high or not den:raise ValueError('bar')
        length=4*Q*num//den
        bars.append(Bar(when,when+high,num,den,key,bar.get('number',str(i+1)),cuts,high-length))
        when+=high
    # The second notated voice can supply a tied note to the first voice.
    # Resolve from score time, independent of XML staff order.
    ordered=sorted(notes,key=lambda z:(z[0].on,z[0].staff,z[0].m,z[0].off,z[0].voice))
    notes=[]
    for n,tie in ordered:
        prev=n
        if 'stop'in tie:
            key=(n.on,n.m,n.voice)
            if key not in open_ties:
                choices=[k for k,z in open_ties.items()if k[:2]==(n.on,n.m) and
                         (z.d,z.staff)==(n.d,n.staff)]
                if len(choices)!=1:raise ValueError('tie join')
                key=choices[0]
            prev=open_ties.pop(key)
            if n.voice!=key[2]:prev.flags.append('voice-change')
            if prev.staff!=n.staff:prev.flags.append('cross-staff')
            prev.flags.extend('renew:'+s for s in n.flags)
            prev.off=n.off;prev.tied+=1
        else:notes.append(n)
        if 'start'in tie:
            key=(n.off,n.m,n.voice)
            if key in open_ties:raise ValueError('double tie')
            open_ties[key]=prev
    if open_ties:raise ValueError('open tie')
    if not notes:raise ValueError('empty staff')
    return Part(notes,bars,sorted(words,key=lambda u:u[0]),grace)

def parse(data,continuo=False):
    root=ET.fromstring(data)
    parts=root.findall('part')
    Q=lcm(960,*(int(v.text)for v in root.iter('divisions')))
    if not 0<Q<=2**24:raise ValueError('resolution')
    tracks=[part(p,Q,continuo and j==len(parts)-1) for j,p in enumerate(parts)]
    def time(t):return [(b.at,b.end,b.n,b.d)for b in t.bars]
    if not tracks or any(time(t)!=time(tracks[0]) for t in tracks[1:]):raise ValueError('alignment')
    return Q,tracks
def score(k,doc,continuo=False):
    return parse(read(k,doc),continuo)
