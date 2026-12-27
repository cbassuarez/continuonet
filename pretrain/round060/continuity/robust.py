"""HWV430 post hoc alignment sanity check with the late malformed frame excluded."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from handel import *
def main():
    info=json.loads((D/'handel.json').read_bytes())
    assert digest(D/'handel.py')==info['code']
    clips=[]
    # ffmpeg aborts on decode errors. Verify the whole 110 s prefix
    # used for registration before repeating without the remaining tail.
    for key,folder,meta in zip(IDS,['imslp','commons'],info['credits']):
        source=V/'corpus15'/folder/(key+'.mp3')
        assert digest(source)==meta['sha256']
        called=subprocess.run(['ffmpeg','-nostdin','-loglevel','error','-xerror','-threads','1','-i',str(source),
            '-t','110','-ar','16000','-ac','1','-f','f32le','-'],capture_output=True,check=True)
        assert not called.stderr and len(called.stdout)==4*110*R
        clips.append(np.frombuffer(called.stdout,'<f4'))
    first,second=clips
    ev=[]
    for k in IDS:
        events=json.loads((V/'corpus14/peaks'/(k+'.json')).read_bytes())['events']
        ev.append([v for v in events if v[0]<110])
    c,h=measure.transients(first)
    a=measure.attacks(np.asarray(ev[0]),c,h)
    left=[[(float(t),int(m),0,0) for t,m in zip(a['t'],a['p']) if lo-.002<=t-.00375<=hi+.002]
        for lo,hi in [r['source'] for r in info['rows']]]
    pool=[r for r in ev[1] if r[2]>=.3 and r[3]>.038]
    results=[]
    for dt in (.025,.04):
        u,v=[profile(x,110,dt) for x in ev]
        shift=tune(u,v)
        forward=warp(u,v,dt,shift)
        reverse=warp(v,u,dt,-shift)
        for seq,row in zip(left,info['rows']):
            assert len(seq)==row['source_n']
            pos=[forward[round(t/dt)] for t,*_ in seq]
            inv=[reverse[round(t/dt)] for t in pos]
            err=st.median(abs(t-a) for t,(a,*_) in zip(inv,seq))
            results.append(dict(start=row['source'][0],step_ms=1000*dt,region=[round(float(pos[0]),3),round(float(pos[-1]),3)],
                        aligned=len(match(seq,pos,pool,shift)),back_error_ms=round(float(err)*1e3,2)))
    print(results)
    write(D/'robust.json',dict(code=digest(Path(__file__)),parent=digest(D/'handel.json'),prefix=110,rows=results))
if __name__=='__main__':main()
