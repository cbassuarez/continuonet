"""One compact figure stream, or a ground and its repeat count. Time is in quarters."""
from dataclasses import dataclass
import math,re,json
from functools import lru_cache
from train import fam,Prior

LET='CDEFGAB';NAT=[0,2,4,5,7,9,11]
ALTER={'#':1,'b':-1,'n':0}
def accidental(letter,sig):
    return int(sig>0 and letter in 'FCGDAEB'[:sig])-int(sig<0 and letter in 'BEADGCF'[:-sig])
def keyinfo(key):
    if isinstance(key,int):
        if not -7<=key<=7:raise ValueError('key signature outside -7..7')
        return key,7*key%12
    match=re.fullmatch('([A-G])([#b]?)(m?)',key)
    if not match:raise ValueError('Use a tonic such as G, Bb or Dm')
    l,a,mode=match.groups()
    sig=[0,2,4,-1,1,3,5][LET.index(l)]+7*ALTER.get(a,0)-3*bool(mode)
    if abs(sig)>7:raise ValueError('Choose a simpler enharmonic spelling')
    return sig,(NAT[LET.index(l)]+ALTER.get(a,0))%12

def midi(p):
    if not re.fullmatch(r'[A-G][#bn]?[1-5]',p):raise ValueError('Pitch needs a spelling and octave, e.g. F#3')
    return NAT[LET.index(p[0])]+ALTER.get(p[1:-1],0)+12*(int(p[-1])+1)

def note_for(m,sig):
    choices=[]
    for i,l in enumerate(LET):
        for alt in [0,-1,1]:
            if (m-NAT[i]-alt)%12:continue
            o=(m-NAT[i]-alt)//12-1
            name=l+{-1:'b',0:'',1:'#'}[alt]+str(o)
            choices.append((abs(alt-accidental(l,sig)),int(bool(alt)),int(alt*sig<0),name))
    return min(choices)[-1]

def interval(name,num,mark,sig):
    letter=LET[(LET.index(name[0])+num-1)%7]
    if num in (1,8) and not mark:return midi(name)%12
    return (NAT[LET.index(letter)]+(ALTER[mark] if mark else accidental(letter,sig)))%12

def stack(token):
    f=token.replace('/','').replace('+','#')
    if f in ('_','0',''):return []
    if f in ALTER:f+='3'
    if f and f[-1] in ALTER:f+='3'
    bits=re.findall('([#bn]?)([2-9])',f)
    if not bits or ''.join(a+s for a,s in bits)!=f:raise ValueError('Unknown figure '+token)
    if len({n for a,n in bits})!=len(bits):raise ValueError('Duplicate interval '+token)
    return [(int(n),a) for a,n in bits]

@dataclass
class Slot:
    b:int
    bass:str
    t:float
    d:float
    event:int
    part:int
    text:str
    role:str
    pcs:tuple
    must:tuple
    degrees:dict
    sig:int
    beat:float
    cycle:int=0
    local:int=0

def decode(name,symbol,sig):
    raw=stack(symbol);role=fam(raw)
    degrees=dict(raw)
    usual={'53':[1,3,5],'_':[1,3,5],'6':[1,3,6],'65':[3,5,6],
           '64':[1,4,6],'43':[3,4,6],'42':[2,4,6],'7':[3,5,7],
           '4':[1,4,5],'9':[3,5,9]}[role]
    if 7 in degrees and 4 in degrees:usual=[4,5,7]
    if 9 in degrees and 7 in degrees:usual=[3,7,9]
    if 6 in degrees and 7 in degrees:usual=[3,6,7]
    if 8 in degrees:usual=[8 if n==1 else n for n in usual]
    nums=list(degrees)+[n for n in usual if n not in degrees]
    mn={n:interval(name,n,degrees.get(n,''),sig) for n in nums[:3]}
    explicit=tuple(sorted(set(interval(name,n,a,sig) for n,a in raw)))
    pcs=list(dict.fromkeys(mn.values()))
    if len(pcs)!=3 or not set(explicit).issubset(pcs):
        raise ValueError(f'{name}:{symbol} needs a different hand layout or spelling')
    return role,tuple(pcs),explicit,mn

def infer(text,key):
    # Figures need a bass. Give one plausible diatonic reading if left open.
    sig,tonic=keyinfo(key)
    prev={};tokens=[t for t in text.replace('|',' | ').split() if t!='|']
    import pitch
    model=pitch.load()
    for j,token in enumerate(tokens):
        symbol=token.split('*')[0]
        cur={}
        for b in range(41,57):
            name=note_for(b,sig)
            if (b-7*sig)%12 not in NAT:continue
            try:
                role,pcs,must,ints=decode(name,symbol.split('-')[0],sig)
            except ValueError:continue
            cost=.025*(b-48)**2
            if j in (0,len(tokens)-1) and (b-tonic)%12:cost+=4
            if j==len(tokens)-2 and b%12==(tonic+7)%12:cost-=1.7
            if role=='6' and (b-tonic)%12 in [3,4,11]:cost-=1.4
            if role in ('7','4','64') and (b-tonic)%12==7:cost-=2.3
            if j==0:cur[b]=(cost,[name],role);continue
            v,path=min((c+model.transition('bass',f'{last},{role}',b-x)+1.8*(x==b)+
                          1.9*(last in ('7','4') and (b-x)%12!=5),p) for x,(c,p,last) in prev.items())
            cur[b]=(cost+v,path+[name],role)
        if not cur:raise ValueError('Cannot supply bass for '+token)
        prev=cur
    return min(prev.values())[1]

def combine(text,key=0,bass=None):
    text=text.replace('♭','b').replace('♯','#').replace('♮','n').replace('–','-').replace('→','-').strip()
    text=text.replace('+','#')
    # A standalone dash is unfigured. Preserve every internal suspension.
    text=re.sub(r'(^|[|:\s])-(?=[*|\s]|$)',r'\1_',text.replace('—','-'))
    text=' '.join('_' if t=='0' else t for t in text.split())
    tokens=text.replace('|',' | ').split()
    if not tokens or set(tokens)=={'|'}:raise ValueError('Missing music')
    if any(t[0] in LET for t in tokens):
        if bass is not None:raise ValueError('Supply the bass once')
        return text,False
    pitches=(bass.replace('|',' ').split() if isinstance(bass,str) else bass)
    if pitches is None:pitches=infer(text,key)
    if len(pitches)!=sum(t!='|' for t in tokens):raise ValueError('Supply one figure group for each bass attack')
    it=iter(pitches)
    return ' '.join(t if t=='|' else next(it)+':'+t for t in tokens),bass is None

def read(text,key=0,meter=3,bass=None):
    sig,tonic=keyinfo(key)
    text,inferred=combine(text,key,bass)
    ts=text.replace('|',' | ').split()
    t=bar=0.;events=[];slots=[]
    for token in ts:
        if token=='|':bar=t;continue
        m=re.fullmatch(r'([A-G][#bn]?[1-5])(?::([^*]+))?(?:\*([\d.]+))?',token)
        if not m:raise ValueError('Cannot read '+token)
        name,ff,d=m.groups()
        b=midi(name);d=float(d or 1)
        if not 35<=b<=64 or not math.isfinite(d) or d<=0:raise ValueError('Bass range B1..E4, positive duration')
        pieces=(ff or '_').split('-')
        if any(not f for f in pieces):raise ValueError(token)
        dur=d/len(pieces)
        for k,f in enumerate(pieces):
            role,pcs,explicit,ints=decode(name,f,sig)
            slots.append(Slot(b,name,t+dur*k,dur,len(events),k,f,role,pcs,explicit,ints,sig,(t+dur*k-bar)%meter,local=len(slots)))
        events.append([b,t,d,1]);t+=d
    return dict(text=text,key=key,sig=sig,tonic=tonic,inferred=inferred,events=events,slots=slots,length=t,meter=meter)
