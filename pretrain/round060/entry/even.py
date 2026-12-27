"""Post hoc capacity control on the same compact hosts with R059's even spread."""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import playback as p
from playback import Counter,reader,verified,inspect,compare,memory42,rise49,D,OUT,keyaudit,digest,capture
from routes import summarize

def rerun(b,raw,cfg,site,mode):
    j=site['j']
    q=reader.chains(**cfg,stroke=dict(mode=mode,event=j))
    heard=verified(q)
    t=q['round024']['strokes24']
    assert t['reference']==b['round024']['sha256'] and t['requested']==j
    if t['status']=='declined':
        assert b['fingering']==q['fingering'] and b['actions']==q['actions'] and b['round024']['sha256']==q['round024']['sha256']
        assert mode=='even'
        return dict(result='declined',why=t['declines'][0]['reason'])
    assert t['status']=='explicit' and t['change']['event']==j
    record=compare(b,raw,q,heard,site)
    if mode=='even':
        rows=q['fingering']['assignments']
        clock=keyaudit.clock(heard[1])
        times=sorted(clock(n['tick'])/960000 for n in rows if n['track']==2 and site['slot_tick']<=n['tick']<site['end'])
        half=rise49.choose('even',q['seed'],j)['width']*500
        assert len(times)==3 and all(abs(y-x-half)<=1.1 for x,y in zip(times,times[1:]))
        # compare() checks the original R049 timing. Replace that test only with
        # the independently verified two equal gaps of the official comparator.
        record['issues']=[s for s in record['issues']if s!='gap']
    else:assert site['explicit']['detail']==record
    seen=[memory42.observations(u,d)for u,d in ((b,raw),(q,heard))]
    changed=[i for i,(a,v) in enumerate(zip(*seen,strict=True))if a!=v]
    if changed:
        assert changed==[j] and seen[0][j]['written']==seen[1][j]['written']
        assert seen[0][j]['x'][1:]==seen[1][j]['x'][1:]
        assert record['issues']==['memory']
        record['activity']=[int(.5+v[j]['x'][0])for v in seen]
        offers=[list(memory42.opportunities(u,[],v))for u,v in zip((b,q),seen,strict=True)]
        record['later']=[[a['event']for a in opts if a['event']>j]for opts in offers]
        record['score_events']=len(q['bass'])
    return dict(result='accepted' if not record['issues']else 'outside',detail=record)
def main():
    p.SCORE=json.loads((OUT/'score.json').read_text())
    r=json.loads((D/'routes.json').read_text())
    tasks=json.loads(p.stored(OUT/'routes.json',r['detail']))
    settings={name:cfg for name,cfg,h in p.jobs(Counter())}
    evidence=[]
    for site in tasks:
        if site['actual']!='compact':continue
        name=site['name']
        cfg=settings[name]
        b=reader.chains(**cfg)
        raw=verified(b)
        same,=[v for v in inspect(b,raw)if v['j']==site['j']]
        assert all(site[k]==v for k,v in same.items())
        site['even']=rerun(b,raw,cfg,site,'even')
        if site['explicit']['result']=='outside':
            record=rerun(b,raw,cfg,site,'rise')
            evidence.append(dict(name=name,j=site['j'],detail=record['detail']))
        print(name,site['j'],site['changes'],site['even']['result'],flush=True)
    summary=summarize(tasks,'even')
    assert summary['n']==45 and len(evidence)==12
    raw=capture.jsonbytes(tasks)
    (OUT/'even.json').write_bytes(raw)
    out=dict(even=summary,original_memory=evidence,details=digest(raw))
    (D/'even.json').write_text(json.dumps(out,indent=1)+'\n')
    print(summary['counts'],summary['chosen'],summary['contrasts'])
if __name__=='__main__':main()
