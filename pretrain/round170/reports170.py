"""Expose diagnostics after fixing the trial. No fit, ranking or feedback data."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from panel170 import L,D,Counter,load,run,json,sha256
def history():
    def rate(rows):
        ret={}
        for section in ('short','long','all'):
            row=[s for r in rows for s in r['slots']if section=='all'or (s['ms']<2100)==(section=='short')]
            def counts(s):
                chords=[tuple(sorted(g))for a,g in s['groups'][1:]if len(g)>1]
                return Counter(slots=1,inside=len(chords),repeats=len(chords)-len(set(chords)),returns=bool(s['speaking']),
                        foreign=any(m%12 not in s['pcs']for t,u,m in s['contacts']),pitches=len(s['contacts']),groups=len(s['groups']))
            ret[section]=dict(sum((counts(s)for s in row),Counter()))
        ret.update(takes=len(rows),left=sum(r['lhTurns']for r in rows))
        return ret
    h={}
    dev=load()
    for n in ('115','120','128','161','165'):
        data=dev if n=='165'else load(n,name='historic')
        rows=[r for k,r in data.items()if r['level']==1]
        assert all(r['seed']==dev[k]['seed']for k,r in data.items())
        h[n]=rate(rows)
    amounts={str(f):rate([r for r in dev.values()if r['level']==f])for f in (0,.25,.5,.75,1.)}
    (L/'history.json').write_text(json.dumps(dict(full=h,amounts=amounts),indent=1))
def exposed():
    run.init('165')
    import pilot170,reader,keyaudit
    from r122 import speak122
    from r127 import space127
    normal=speak122.before,space127.retry
    pilot170.install('matched')
    matched=speak122.before,space127.retry
    rows={}
    for name in ('chaconne','passacaille'):
        source=json.loads((L.parent/'round166'/f'{name}-8845.json').read_bytes())
        for j,(job,reply)in enumerate(zip(source['jobs'],source['replies'])):
            c={k:v for k,v in job.items()if k not in ('silent','tries')}
            c['seed']=reply['seed']
            row={}
            for arm,m in [('stock',normal),('policy',matched)]:
                speak122.before,space127.retry=m
                p=reader.chains(**c);r=p['round024']
                midi=reader.verified24(p)
                if arm=='stock':assert r['sha256']==reply['sha256']
                assert sha256(midi).hexdigest()==r['sha256']
                keep=job.get('continuation',{}).get('keep')
                visible=[x for x,s in zip(p['voicelines'],p['structure'])if keep is None or s['event']<keep]
                row[arm]=dict(seed=c['seed'],digest=r['sha256'],speaking=sum('speaking'in v for v in visible),
                         issued=[i for i,v in enumerate(visible)if 'couple170'in v])
            rows[name+str(j)]=row
            print(name,j,row['stock']['seed'],row['stock']['speaking'],row['policy']['issued'],flush=True)
    pins={f:sha256((D/f).read_bytes()).hexdigest()for f in ('couple170.py','dispatch170.py')}
    (L/'exposed.json').write_text(json.dumps(dict(rows=rows,pins=pins),indent=1))
if __name__=='__main__':
    history()
    if '--exposed'in sys.argv:exposed()
