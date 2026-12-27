"""Evaluate the build with its narrower bass gate on planned and exposed requests."""
from pathlib import Path
import sys,json,traceback
sys.path.insert(0,str(Path(__file__).resolve().parent))
from check import *

def main():
    meta=get(D.parent/'candidate.json')
    assert meta['parent']==SEAL
    player=ROOT/'local/round061'/meta['source']
    init(player,meta['after_sha256'])
    import reader
    from r061 import arrival61 as built
    assert reader.chains is reader.round061 and Path(built.__file__).resolve().parent==player/'r061'
    rows=[];totals={};captures=[]
    cases=get(D/'panel.json')
    designs=get(D/'frozen.json')['designs']
    for stage in ('dev','held','prior'):
        data=Counter()
        for (k,cfg,clock),(_,p,err) in zip(configs(stage),load(stage),strict=True):
            expected=designs[cases[int(k)]['line']]['approaches'] if stage=='held' else None
            if stage=='prior':
                positions=list(built.join29.sevenths(p,None))
                assert len(positions)==cfg['passes']
                if all(min(built.guard55.coverage(p,i))>=built.MIN for i in positions):continue
            label=stage+'-'+k
            q=None
            try:
                old=fixed.encode(cfg)
                with fixed.fixed(clock) if clock else nullcontext():
                    q=reader.chains(**cfg)
                assert fixed.encode(cfg)==old
                t=compare(p,q,expected)
                a,b=t['before'],t['after']
                role=b['joins']
                if stage=='held':assert all(j['quality']==cases[int(k)]['degree'] for j in role)
                if t['edits']:
                    rr=q['round024']['arrival61']
                    export=built.join29.judge(q,{},None,None)
                    assert not export['edits'] and not export['pause_ms'] and export['source']==b['midi']
                    assert Counter(map(built.ledger24.canonical,export['after']['body']['physical']['rows']))==Counter(
                        map(built.ledger24.canonical,q['fingering']['assignments']))
                    for at,m,h,old,end in t['edits']:
                        if h==0:
                            slot=rr['slot']
                            s=q['structure'][slot]
                            assert m==s['b'] and q['instrument']=='harpsichord'
                            assert s['d']*q['trajectory'][slot]['mpb']>=1500000
                            assert .45429<=(end-at)/round(s['d']*960)<=1
                else:assert 'arrival61' not in q['round024']
                entry=dict(label=label,original=a['midi'],midi=b['midi'],edits=t['edits'],
                    windows=[[x['i'],x['before'],y['before'],x['after']] for x,y in zip(a['joins'],role,strict=True)],
                    issues=b['checks'])
                rows.append(entry)
                data.update(played=1,changed=bool(t['edits']),motions=b['motions'],priors=b['priors'],
                            waves=b['wave'],issues=len(b['checks']),joins=len(role),contacts=b['notes'],
                            before=sum(x['passed'] for x in a['joins']),after=sum(x['passed'] for x in role))
                print(label,'ok',t['edits'],flush=True)
            except Exception:
                error=traceback.format_exc()[-1300:]
                print(label,error,flush=True)
                rows.append(dict(label=label,error=error))
                data['errors']+=1
            captures.append((label,q))
        totals[stage]=data
    (OUT/(player.name+'-verified.gz')).write_bytes(gzip.compress(pickle.dumps(captures,5),mtime=0))
    result=dict(archive=meta['after_sha256'],base=SEAL,lock=FROZEN,
                module=sha(Path(built.__file__).read_bytes()),totals=totals,rows=rows)
    dest=D/(player.name+'.json')
    if dest.exists():assert get(dest)==result
    else:dest.write_text(json.dumps(result,indent=1)+'\n')
    print(totals)
    assert all(not row.get('issues') and not row.get('errors') for row in totals.values())
if __name__=='__main__':main()
