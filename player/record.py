"""Keep the score in quarters. Render MIDI and audio through one performed tempo map."""
from pathlib import Path
from functools import lru_cache
import json,math,struct,sys
import numpy as np
import acoustics11
from instrument import render as r
from sound import room
from midi import vlq
from play import perform

PPQ=960

def clock(p):
    # The same causal tempo events the keybed executed, already rounded.
    pts=[(round(n[1]*PPQ),a['mpb']) for n,a in zip(p['bass'],p['trajectory'])]
    tick=0;second=0.;prev=pts[0][1]
    data=[]
    for t,mpb in pts:
        second+=(t-tick)/PPQ*prev*1.e-6
        data.append((t,second,mpb))
        tick=t;prev=mpb
    table=np.array(data)
    def sec(q):
        t=round(q*PPQ)
        i=np.searchsorted(table[:,0],t,side='right')-1
        return float(table[i,1]+(t-table[i,0])/PPQ*table[i,2]*1e-6)
    return data,sec

def midi(p,path,table,events):
    def track(items):
        x=bytearray();t=0
        for tick,priority,d in sorted(items):
            x+=vlq(tick-t);t=tick;x+=d
        x+=b'\x00\xff\x2f\x00'
        return b'MTrk'+struct.pack('>I',len(x))+x
    metro=[(t,0,b'\xff\x51\x03'+dur.to_bytes(3,'big')) for t,s,dur in table]
    den=4 if float(p['meter']).is_integer() else 8
    beats,den=p.get('time_signature',(round(p['meter']*den/4),den))
    metro.append((0,-3,b'\xff\x58\x04'+bytes([beats,den.bit_length()-1,96//den if 'time_signature' in p else 24,8])))
    metro.append((0,-2,b'\xff\x59\x02'+bytes([p['sig']%256,int(str(p['key']).endswith('m'))])))
    for pl in p['plans']:
        name=(str(pl['id']+1)+' '+pl['texture']).encode()
        metro.append((round(pl['start']*PPQ),1,b'\xff\x06'+vlq(len(name))+name))
    blob=b'MThd'+struct.pack('>IHHH',6,1,4,PPQ)+track(metro)
    for j,title in enumerate([b'Written bass',b'Left hand additions',b'Right hand']):
        items=[(0,-2,b'\xff\x03'+vlq(len(title))+title),(0,-1,bytes([192+j,19 if p['instrument']=='organ' else 6]))]
        for pitch,t,u,tr in events:
            if tr==j:items.extend([(t,1,bytes([144+j,pitch,80])),(u,0,bytes([128+j,pitch,0]))])
        blob+=track(items)
    path.write_bytes(blob)

@lru_cache(8192)
def pipe(m,n):
    return r.voice('organ8',m,n)

def export(p,stem):
    if not stem or Path(stem).name!=stem or '.' in stem:raise ValueError('Use a simple file stem, without an extension')
    p['tuning']='quarter-comma meantone, A415'
    p['temperament']=r.tuning(n['m'] for n in p['actions'])
    Path('listening').mkdir(exist_ok=True);Path('results').mkdir(exist_ok=True)
    base=Path('listening')/stem
    table,sec=clock(p)
    ticks=[[n['m'],round(n['on']*PPQ),round(n['end']*PPQ),0 if n['bass'] else 1 if n['hand']=='L' else 2] for n in p['actions']]
    midi(p,base.with_suffix('.mid'),table,ticks)
    dur=sec(p['length'])+1.8
    x=np.zeros((r.frames(dur+.65),2),dtype=np.float32)
    organ=p['instrument']=='organ'
    upper=acoustics11.registered(p)
    for j,(m,t,u,h) in enumerate(ticks):
        a=r.frames(.13+sec(t/PPQ));b=r.frames(.13+sec(u/PPQ))
        if organ:z=pipe(m,b-a)
        else:z=r.voice('harpsichord',m,b-a)
        assert b>a
        end=min(len(x),a+len(z))
        x[a:end]+=z[:end-a]
        if upper[j]:
            z=acoustics11.octave(organ,m,b-a)
            end=min(len(x),a+len(z))
            x[a:end]+=z[:end-a]
        if not organ:
            z=r.sample('release',m);end=min(len(x),b+len(z))
            x[b:end]+=.36*z[:end-b]
    x=x[:r.frames(dur)]
    if not organ:x=room(x)
    x[-r.frames(.22):]*=np.linspace(1,0,r.frames(.22))[:,None]
    level,peak=r.meter(x)
    x*=10**(min(-19.8-level,-2.4-peak)/20)
    if 'registration' in p or 'cadence_pairs' in p:
        p['acoustics']=acoustics11.measure(p,x,sec,upper,.13)
    args,buf=r.audio(x)
    r.ff('-y',*args,'-b:a','256k','-metadata','title='+p.get('title',stem),str(base.with_suffix('.mp3')),data=buf)
    del x,buf
    for pl in p['plans']:
        pl['seconds']=round(.13+sec(pl['start']),3)
    p['gain_info']=dict(seconds=round(dur,3),nominal_ppq=PPQ,offset=.13)
    Path('results/'+stem+'.json').write_text(json.dumps(p,indent=1))
    print(stem,round(dur,2),len(ticks),flush=True)
def run(names):
    entries=json.loads(Path('inputs/demos.json').read_text())
    for name in names or entries:
        config=entries[name]
        export(perform(**config),name)
if __name__=='__main__':run(sys.argv[1:])
