"""Offline 44.1 kHz stereo continuo. Requires Python 3.10+, NumPy and FFmpeg."""
import json, re, subprocess, argparse
from functools import lru_cache
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
BANK = json.loads((HERE / 'samples.json').read_text())['items']
SR = 44100
# One chromatic keyboard, anchored at A4. Each ordinary fifth is the
# fourth root of five, so four fifths reduced by two octaves give 5:4.
A4=415.
FIFTH_INDEX=(-3,4,-1,-6,1,-4,3,-2,5,0,-5,2)
NAMES=('C','C#','D','Eb','E','F','F#','G','G#','A','Bb','B')
TEMPER=tuple(float((300*np.log2(5)-700)*i) for i in FIFTH_INDEX)
stats,matches,damped={},[],[]

def target(m):
    step=FIFTH_INDEX[m%12]
    return A4*5**(step/4)*2**((m-69-7*step)//12)

def tuning(keys):
    return dict(reference_hz=A4,reference_key=69,temperament='quarter-comma meantone',
          wolf='G# to Eb',key_names=NAMES,offsets_from_equal_at_415_cents=TEMPER,
          target_hz={str(m):target(int(m)) for m in sorted(set(keys))},
          scale='instrument/meantone415.scl',mapping='instrument/meantone415.kbm')

def frames(seconds): return round(seconds * SR)
def db(x): return 10 * np.log10(np.mean(x*x) + 1e-16)
def ff(*args, data=None):
    p = subprocess.run(['ffmpeg','-nostdin','-hide_banner','-nostats',*args],input=data,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if p.returncode: raise RuntimeError(p.stderr.decode())
    return p.stdout,p.stderr.decode()
def audio(x):
    return ['-f','f32le','-ar',str(SR),'-ac','2','-i','-'], x.astype('<f4').tobytes()
def meter(x):
    args,data = audio(x)
    _,log = ff(*args,'-af','ebur128=peak=true','-f','null','-',data=data)
    return [float(re.findall(key+r'\s+(-?\d+\.\d)',log)[-1]) for key in ['I:','Peak:']]
def cents(x,f):
    # Locate the fundamental in both channels. Averaging across partials
    # detunes the fundamental of inharmonic plucked strings.
    a=x[frames(.12):frames(1.25)]
    z=np.linalg.norm(np.fft.rfft(np.hanning(len(a))[:,None]*a,SR*6,axis=0),axis=1)
    pos=f*6
    start,stop=round(pos*.982),round(pos*1.018)
    i=start+np.argmax(z[start:stop])
    l,c,r=np.log(z[i-1:i+2]+1e-14)
    peak=i+.5*(l-r)/(l+r-2*c)
    return float(1200*np.log2(peak/pos))
@lru_cache(None)
def sample(rank,m):
    src=min((i for i in BANK if i['label']==rank),key=lambda i:(abs(i['m']-m),i['m']))
    root=src['m']
    if abs(m-root)>1: raise ValueError(f'MIDI {m} beyond sample coverage')
    path=HERE/'cache'/src['file']
    if path.with_suffix('.flac').is_file(): path=path.with_suffix('.flac')
    raw=ff('-i',str(path),'-ar',str(SR),'-ac','2','-f','f32le','-')[0]
    x=np.frombuffer(raw,dtype='<f4').reshape(-1,2).copy()
    f=440*2**((root-69)/12)*(2 if rank=='organ4' else 1)
    drift=0 if rank=='release' else cents(x,f)
    if abs(drift)>25: raise ValueError('Check tuning of '+src['file'])
    # 440 Hz describes the source library before recording drift.
    goal_hz=target(m)*(2 if rank=='organ4' else 1)
    hz=round(SR*goal_hz/(f*2**(drift/1200)))
    args,data=audio(x)
    raw=ff(*args,'-af',f'asetrate={hz},aresample={SR}:filter_size=64','-f','f32le','-',data=data)[0]
    x=np.frombuffer(raw,dtype='<f4').reshape(-1,2).copy()
    # Keep the natural onset and the sound of moving air intact.
    if rank.startswith('organ'):
        rms=db(x[frames(.3):frames(1.4)])
        goal=np.interp(m,[42,74],[-23.5,-26])-(6 if rank=='organ4' else 0)
        gain=.86*(goal-rms)
    elif rank=='harpsichord':
        rms=db(x[:frames(.3)])
        gain=.85*(np.interp(m,[42,74],[-23.7,-25])-rms)
    else:
        gain=min(8,.8*(-45-db(x[:frames(.12)])))
    stats[rank+str(m)]={'sample':src['file'],'target_hz':goal_hz if rank!='release' else None,'resample_rate':hz,'offset_cents':round(drift,2),'gain_db':round(float(gain),2)}
    x*=10**(gain/20)
    return x
def damp_attack(x,n,edge,energy):
    """Release during pipe speech. Use the original attack and a declining
    gain curve estimated from the recording's own room decay."""
    step=frames(.01)
    index=edge//step
    env=np.sqrt(np.maximum(0,energy[index:]))
    env=np.convolve(np.pad(env,(1,1),mode='edge'),[.25,.5,.25],mode='valid')
    env=np.minimum.accumulate(env/max(1.e-8,env[0]))
    length=min(len(x)-n,(len(env)-1)*step,frames(.72))
    # The short event never splices to an unrelated full-volume pipe phase.
    # Crossfade to silence over the last ten milliseconds.
    z=x[:n+length].copy()
    if length:
        vol=np.interp(np.arange(length)/step,np.arange(len(env)),env)
        z[n:]*=vol[:,None]
    return z
def organ(x,n):
    # Locate the end of speech. Match the unplayed steady-state audio just
    # before the recorded release to the audio at the requested key lift.
    block=frames(.01)
    energy=(x[:len(x)//block*block].reshape(-1,block,2)**2).mean(axis=(1,2))
    edge=np.flatnonzero(energy>np.median(energy[30:120])*.30)[-1]*block
    if n>edge-frames(.12):
        # Reuse a long segment of stable speech, never the initial attack.
        # For each join the target and source must be in phase in both ears.
        width=frames(.1)
        end=edge-frames(.45)
        src=frames(1.1)
        ref=x[end-width:end]
        search=x[src:src+width+frames(.04)]
        dot=sum(np.correlate(search[:,k],ref[:,k],'valid') for k in (0,1))
        power=np.r_[0,np.cumsum((search.astype(float)**2).sum(axis=1))]
        norm=dot/np.sqrt((power[width:]-power[:-width])*np.sum(ref**2)+1e-24)
        src+=int(norm.argmax())
        matches.append(float(norm.max()))
        w=.5-.5*np.cos(np.linspace(0,np.pi,width))[:,None]
        bridge=ref*(1-w)+x[src:src+width]*w
        block=np.vstack((bridge,x[src+width:end-width]))
        repeats=int(np.ceil((n+frames(.12)-edge)/len(block)))
        x=np.vstack((x[:end-width],np.tile(block,(repeats,1)),x[end-width:]))
        edge+=len(block)*repeats
    width=min(frames(.075),n//2)
    end=n-min(frames(.045),n//4)
    start=end-width
    center=edge-min(frames(.045),n//4)-width
    radius=frames(.015)
    ref=x[start:end]
    segment=x[center-radius:center+width+radius]
    dot=sum(np.correlate(segment[:,k],ref[:,k],'valid') for k in (0,1))
    e=np.r_[0,np.cumsum((segment.astype(float)**2).sum(axis=1))]
    corr=dot/np.sqrt((e[width:]-e[:-width])*np.sum(ref**2)+1e-24)
    pos=center-radius+int(corr.argmax())
    ratio=float(np.sqrt(np.sum(ref**2)/(np.sum(x[pos:pos+width]**2)+1e-24)))
    if n<frames(.5) and (float(corr.max())<.86 or not .58<=ratio<=1.72):
        damped.append((n/SR,round(float(corr.max()),5)))
        return damp_attack(x,n,edge,energy)
    matches.append(float(corr.max()))
    z=x[pos:].copy()
    w=.5-.5*np.cos(np.linspace(0,np.pi,width))[:,None]
    z[:width]=ref*(1-w)+z[:width]*w
    return np.vstack((x[:start],z))
def voice(rank,m,n):
    x=sample(rank,m)
    if rank.startswith('organ'): return organ(x,n)
    if rank=='release': return x.copy()
    out=x[:n+frames(.35)].copy()
    # Bass strings take longer to damp. The separately recorded action
    # transient is layered at key-up, independently of the string decay.
    tau=np.interp(m,[42,74],[.052,.026])
    if len(out)>n: out[n:]*=np.exp(-np.arange(len(out)-n)/(tau*SR))[:,None]
    return out
def mix(events,ranks,bpm):
    q=60/bpm
    x=np.zeros((frames(max(t+d for _,t,d,_ in events)*q+2.2),2))
    for m,t,d,bass in events:
        for rank in ranks:
            start=frames((t+(d if rank=='release' else 0))*q)
            z=voice(rank,int(m),frames(d*q))
            fade=frames(.0004)
            z[:fade]*=np.linspace(0,1,fade)[:,None]
            z[-440:]*=np.linspace(1,0,440)[:,None]
            x[start:start+len(z)]+=z
    return x[:frames(max(t+d for _,t,d,_ in events)*q+1.25)]
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('take',nargs='?',default=str(HERE/'take.json'))
    parser.add_argument('--index',type=int,default=5)
    parser.add_argument('--bpm',type=float,default=90)
    parser.add_argument('--out',type=Path,default=HERE/'renders')
    opt=parser.parse_args()
    if opt.bpm<=0: parser.error('Check tempo')
    take=json.loads(Path(opt.take).read_text())
    if isinstance(take,list): take=take[opt.index]
    if not take['events'] or any(m!=int(m) or not 35<=m<=84 or t<0 or d*60/opt.bpm<.04 for m,t,d,_ in take['events']): parser.error('Expected MIDI 35–84, nonnegative onset and at least 40 ms per note')
    stats,matches,damped={},[],[]
    opt.out.mkdir(parents=True,exist_ok=True)
    sets={'01-Harpsichord':['harpsichord','release'],'02-Organ-8':['organ8']}
    if any(i['label']=='organ4' for i in BANK):sets['03-Organ-8-4']=['organ8','organ4']
    mixes={name:mix(take['events'],ranks,opt.bpm) for name,ranks in sets.items()}
    measures={name:meter(x) for name,x in mixes.items()}
    level=min([-20]+[lufs-peak-2 for lufs,peak in measures.values()])
    final={}
    for name,x in mixes.items():
        x*=10**((level-measures[name][0])/20)
        final[name]=dict(zip(['LUFS','dBTP'],meter(x)))
        args,data=audio(x)
        ff('-y',*args,'-c:a','pcm_s24le',str(opt.out/(name+'.wav')),data=data)
    args,data=audio(np.concatenate(list(mixes.values())))
    ff('-y',*args,'-b:a','256k',str(opt.out/'Comparison.mp3'),data=data)
    meta={'take':take['name'],'A4':A4,'offsets':TEMPER,'bpm':opt.bpm,'meters':final,'minimum_stereo_splice_correlation':min(matches,default=None),'decay_envelopes':len(damped),'samples':stats}
    (opt.out/'measurements.json').write_text(json.dumps(meta,indent=2)+'\n')
    print(final,'min splice correlation',min(matches,default=None),'release envelopes',len(damped))
