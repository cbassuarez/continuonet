"""Separate check with additional performers. No note or timing rows released."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from report import *
sys.path.insert(0,str(V))
import sound14
IDS=('m15_jjohnson-bach_08','m15_kmcintosh-bach_04','m15_kshao-jsbach_13')
def recordings():
    meta=json.loads((V/'corpus15/magna/index.json').read_bytes())
    for key in IDS:
        item=meta[key]
        source=V.parent/'sources15'/(key+'.mp3')
        assert digest(source)==item['sha256'] and item['license']=='CC BY-NC-SA 1.0'
        x=samples(source)[:-35*R]
        assert abs(len(x)/R-item['seconds_scanned'])<.01
        yield key,item,x
def broad(x):
    # Pick prominent maxima in 30ms windows, 2ms sampling. Compare three cuts.
    n=288;hop=32
    frames=np.lib.stride_tricks.sliding_window_view(x[:45*R],n)[::hop]
    flux=[]
    for k in range(0,len(frames)-4,1000):
        w=frames[k:k+1004]
        v=np.abs(np.fft.rfft(w*np.hanning(n),512))[:,6:190]**.55
        flux.extend(np.maximum(0,v[4:]-v[:-4]).sum(1))
    rise=np.array(flux)
    maxima=np.flatnonzero(rise==np.lib.stride_tricks.sliding_window_view(np.pad(rise,15),31).max(1))
    counts={}
    for cut in (.45,.60,.75):
        times=[]
        for j in maxima:
            region=rise[max(0,j-350):j+351]
            if rise[j]>=cut*max(region.max(),np.quantile(rise,.98)):times.append(j*2)
        gaps=np.diff(times)
        v=np.quantile(gaps,[.1,.5,.9]).tolist()
        counts[cut]=dict(n=len(times),p10_med_p90=v,over_1_5x_med=int((gaps>1.5*v[1]).sum()))
    return counts
def main():
    assert sys.dont_write_bytecode and __debug__
    assert json.loads((D/'locked.json').read_bytes())=={f:digest(D/f) for f in ('PLAN.md','LOCK.md','screen.py','acoustic.py','report.py')}
    records=[]
    for key,item,x in recordings():
        peaks,offset=sound14.taps(x)
        mask=masks(offset);arms={}
        for arm,(cut,cap) in ARMS.items():
            runs1=[dict(id=key,**metrics(x,s,c,mask)) for s,c in runs(peaks,cut,cap)]
            arms[arm]=runs1
        for arm,rows in arms.items():
            for r in rows:
                r['stable']=any(overlap(r,o)>=.7 for k in ('loose','strong') if k!=arm for o in arms[k])
                r['confident']=bool(keep(r) and r['attacks']==r['n'] and r['rank2']>=.8*r['n'] and r['high_rivals']<=.22*r['n'] and r['stable'])
        details=dict(id=key,player=item['player'],work=item['work'],source=item['url'],license=item['license'],sha256=item['sha256'],
            seconds=len(x)/R,flux=broad(x),arms={k:summary(l) for k,l in arms.items()},
            opening=summary([r for r in arms['central'] if r['stop']<=45]),
            periods=[r for r in arms['central'] if keep(r)])
        records.append(details)
        print(key,details['arms']['central'],details['flux'],flush=True)
    write(D/'control.json',dict(plan=digest(D/'CHECK.md'),screen=digest(D/'locked.json'),
            detector=digest(V/'sound14.py'),code=digest(Path(__file__)),recordings=records))
if __name__=='__main__':main()
