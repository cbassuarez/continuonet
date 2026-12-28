"""Counterbalanced in-process comparison of pure classifiers on the ordinary reader."""
import hashlib, json, sys, time
from pathlib import Path
from statistics import median
sys.path.insert(0, str(Path(__file__).resolve().parent))
from study import HERE, stage, cases
import shape_cache

def digest(p):
    import reader, record, acoustics11
    from r024.ledger24 import fingerprint
    midi=reader.verified24(p)
    sec=record.clock(p)[1]
    at=lambda q:sec(round(q*960)/960)
    schedule=dict(bass=[at(b[1]) for b in p['bass']],length=at(p['length']),
                notes=[[n['m'],at(n['on']),at(n['end']),int(u)]
                       for n,u in zip(p['actions'],acoustics11.registered(p),strict=True)])
    return dict(midi=hashlib.sha256(midi).hexdigest(),schedule=fingerprint(schedule),
               evidence=p['round024']['evidence'],actions=len(p['actions']))

def pair(reader,candidates,name,opts,reverse,clear):
    import ornament11, inflect13
    # Same allocations, weight cache and prior-pattern cache before either measurement.
    prefix=digest(reader.chains(**opts))
    entries=[]
    for n in ((1,0,0,1) if reverse else (0,1,1,0)):
        ornament11.family,inflect13.run=candidates[n]
        if clear:
            ornament11._cached_family.cache_clear()
            inflect13._cached_run.cache_clear()
        start=time.perf_counter_ns()
        cpu=time.thread_time_ns()
        p=reader.chains(**opts)
        took=time.thread_time_ns()-cpu
        elapsed=time.perf_counter_ns()-start
        assert digest(p)==prefix, (name,opts['seed'])
        entries.append(dict(variant=n,cpu_ms=took/1e6,wall_ms=elapsed/1e6))
    return dict(name=name,seed=opts['seed'],**prefix,times=entries)

def stats(data):
    def totals(row,metric):
        return [sum(t[metric]for t in row['times'] if t['variant']==v) for v in (0,1)]
    out={}
    for metric in ('cpu_ms','wall_ms'):
        rows=[totals(row,metric) for row in data]
        gains=[100*(a-b)/a for a,b in rows]
        p,q=map(sum,zip(*rows))
        out[metric]=dict(n=len(rows),faster=sum(x>0 for x in gains),median_pct=round(median(gains),3),
                         pooled_pct=round(100*(p-q)/p,3),parent=round(p,2),candidate=round(q,2))
    return out

def report(data):
    result={}
    for group in ('all','short','long','organ','harpsichord'):
        result[group]=stats([row for row in data if group=='all' or group in row['name']])
    return result

def run(starts,out,clear=False):
    with stage() as folder:
        shape_cache.install(folder)
        import reader,ornament11,inflect13
        candidates=[(ornament11._cached_family.__wrapped__,inflect13._cached_run.__wrapped__),
                    (ornament11.family,inflect13.run)]
        for name,opts in cases(76800):
            reader.chains(**opts)
        rows=[]
        for i,start in enumerate(starts):
            for j,(name,opts) in enumerate(cases(start)):
                reverse=bool((i+j//2+j)%2)
                rows.append(pair(reader,candidates,name,opts,reverse,clear))
                (HERE/(out+'.json')).write_text(json.dumps(rows,indent=2)+'\n')
            print(out,start,stats(rows),flush=True)
        summary=report(rows)
        print(json.dumps(summary,indent=2))
        (HERE/(out+'-summary.json')).write_text(json.dumps(summary,indent=2)+'\n')

if __name__=='__main__':
    run([76824,76832,76840,76848], 'development')
