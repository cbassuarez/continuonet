"""Interleaved wall and process measurements against one mounted native reader."""
from time import perf_counter,process_time
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from statistics import median,mean,quantiles
from panel170 import run,L,json,Counter
from more170 import extra
def main(mode='matched',source='probe'):
    run.init('165')
    import reader,couple170,pilot170
    from r122 import speak122
    from r127 import space127
    base=(speak122.before,space127.retry)
    pilot170.install(mode)
    active=(speak122.before,space127.retry)
    original=couple170.install
    calls=Counter()
    def meter(env,spec):
        calls['replays']+=1
        return original(env,spec)
    couple170.install=meter
    rows={}
    def measure(c,arm):
        speak122.before,space127.retry=active if arm else base
        t=perf_counter()
        u=process_time()
        p=reader.chains(**c)
        cost=process_time()-u
        wall=perf_counter()-t
        return dict(cpu=round(cost*1000,3),wall=round(wall*1000,3),midi=p['round024']['sha256'],
            marked=sum('couple170'in r for r in p['voicelines']))
    for j,(label,c)in enumerate(extra(source)):
        if c['florid']!=1:continue
        if j==0:
            measure(c,False)
            measure(c,True)
        calls.clear()
        rec={}
        for arm in ([False,True]if j%2 else [True,False]):
            rec['trial'if arm else 'normal']=measure(c,arm)
        rows[label]=dict(rec,replays=calls['replays'])
        if len(rows)%10==0:print(len(rows),flush=True)
    summary={}
    for name,sub in [('all',list(rows.values())),('rehearsed',[r for r in rows.values()if r['replays']])]:
        if not sub:continue
        z=summary[name]=dict(n=len(sub),replayed=sum(r['replays']for r in sub),issued=sum(r['trial']['marked']for r in sub))
        for key in ('cpu','wall'):
            a=[r['normal'][key]for r in sub];b=[r['trial'][key]for r in sub]
            delta=[y-x for x,y in zip(a,b)]
            def stats(x):return [round(t,2)for t in (mean(x),median(x),quantiles(x,n=20,method='inclusive')[-1])]
            z[key]=dict(normal=stats(a),trial=stats(b),delta=stats(delta))
    print(summary,flush=True)
    (L/f'latency-{source}-{mode}.json').write_text(json.dumps(dict(rows=rows,stats=summary),indent=1))
if __name__=='__main__':main(*sys.argv[1:])
