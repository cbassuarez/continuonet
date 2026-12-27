"""Separated diagnostic for the original-clock control and R059 unmodified explicit rise."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import playback as p
from playback import D,OUT,Counter,json,verified,reader,inspect,compare,try_host,digest,patch,capture
import play

def clock_trial(cfg,b,raw,site):
    original=play.perform
    mpb=[a['mpb'] for a in b['trajectory']]
    def matched(*a,**kwargs):return original(*a,**dict(kwargs,clock33=mpb))
    with patch.object(play,'perform',matched):
        try:base=reader.chains(**cfg)
        except reader.NoReading:return dict(result='sham_refused')
        verified(base)
        if b['round024']['sha256']!=base['round024']['sha256'] or b['fingering']!=base['fingering']:
            return dict(result='sham_mismatch')
        q,attempts=try_host(cfg,site)
    assert play.perform is original
    if q is None:return dict(result='refused',attempts=attempts)
    final=verified(q)
    if q['round024']['sha256']==b['round024']['sha256']:
        assert q['fingering']==b['fingering']
        return dict(result='unchanged',attempts=attempts)
    diff=compare(b,raw,q,final,site)
    return dict(result='accepted' if not diff['issues'] and attempts.get('offer')else 'outside',attempts=attempts,detail=diff)

def explicit(cfg,b,raw,site):
    q=reader.chains(**cfg,stroke=dict(mode='rise',event=site['j']))
    final=verified(q)
    evidence=q['round024']['strokes24']
    assert evidence['reference']==b['round024']['sha256'] and evidence['requested']==site['j']
    if evidence['status']=='declined':
        assert b['round024']['sha256']==q['round024']['sha256'] and b['fingering']==q['fingering'] and b['actions']==q['actions']
        return dict(result='declined',why=evidence['declines'][0]['reason'])
    assert evidence['status']=='explicit' and evidence['change']['event']==site['j']
    diff=compare(b,raw,q,final,site)
    return dict(result='outside' if diff['issues'] else 'accepted',detail=diff)

def summarize(cases,kind):
    rows=[r for r in cases if kind in r]
    accepted=[r for r in rows if r[kind]['result']=='accepted']
    outcome=Counter(r[kind]['result']for r in rows)
    def effect(r,k):
        return ('change'if k in r['changes']else 'same')
    return dict(n=len(rows),counts=outcome,accepted_by_direction=Counter(r['actual']+'-to-'+r[kind]['detail']['new']for r in accepted),
        with_prior=sum(r['j']>0 for r in accepted),with_dyad=sum(bool(r['dyads'])for r in accepted),
        issues=Counter(x for r in rows for x in r[kind].get('detail',{}).get('issues',[])),
        reasons=Counter(r[kind]['why']for r in rows if 'why'in r[kind]),
        prefiltered=Counter(k for r in rows for k in r['changes']),
        chosen=Counter(k for r in accepted for k in r['changes']),
        contrasts={k:sum(effect(r,'both')!=effect(r,k)for r in accepted)for k in p.ARMS if k!='both'},
        changes=[dict(name=r['name'],event=r['j'],old=r['actual'],new=r[kind]['detail']['new'],
            ms=r[kind]['detail']['new_width'],selected=r['changes'],dyads=r['dyads'],triple=r['triple'])for r in accepted])

def main():
    p.SCORE=json.loads((OUT/'score.json').read_text())
    baseline=json.loads((D/'play.json').read_text())
    assert not baseline['errors']
    cases=[]
    for trial,(name,cfg,sha) in zip(map(json.loads,p.stored(OUT/'play.jsonl',baseline['details']).splitlines()),p.jobs(Counter()),strict=True):
        assert trial['name']==name
        if not trial['sites']:continue
        b=reader.chains(**cfg)
        data=verified(b)
        assert b['round024']['sha256']==trial['base']
        for site,prev in zip(inspect(b,data),trial['sites'],strict=True):
            assert all(prev[k]==site[k]for k in site)
            row=dict(name=name,**prev)
            if prev['changes']:row['matched']=clock_trial(cfg,b,data,site)
            if site['actual']=='compact':row['explicit']=explicit(cfg,b,data,site)
            cases.append(row)
            if 'matched'in row or 'explicit'in row:
                print(name,site['j'],site['actual'],prev['changes'],[row[k]['result'] if k in row else '-'for k in ('matched','explicit')],flush=True)
    raw=capture.jsonbytes(cases)
    (OUT/'routes.json').write_bytes(raw)
    summary={k:summarize(cases,k)for k in ('matched','explicit')}
    summary.update(detail=digest(raw),source=baseline['details'])
    (D/'routes.json').write_text(json.dumps(summary,indent=1)+'\n')
    for k in ('matched','explicit'):print(k,summary[k]['counts'],summary[k]['chosen'],summary[k]['contrasts'])
if __name__=='__main__':main()
