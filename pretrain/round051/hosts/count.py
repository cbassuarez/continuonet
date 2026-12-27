"""Exact statement, nearest full signature, or nearest unlabelled chord."""
import json,sys
from pathlib import Path
from collections import Counter,defaultdict
sys.path.insert(0,str(Path(__file__).resolve().parent))
import probe as p
import six

def loose(w):return w[:1]+w[2:]

def analyze(row,prior_written=None):
    written=row['written'];prior=row['prior']
    limits=row['limits']
    native={e['event']:e for e in row['offers']}
    assert not prior or len(prior)==len(prior_written)
    result=[]
    for gate in row['gates']:
        j=gate['j']
        c=next(i for i,(a,b) in enumerate(zip(limits,limits[1:])) if a<=j<b)
        start,stop=limits[c:c+2]
        old=written[limits[c-1]:start] if c else prior_written[-(stop-start):] if prior_written else None
        h=(prior+row['seen'][:j])[-16:]
        h=h[1+max((k for k,e in enumerate(h) if e is None),default=-1):]
        target,=written[j]
        assert target==row['seen'][j]['written']
        def find(test,order):
            return next((l for l in order if l<=len(h) and test(h[-l]['written'])==test(target)),None)
        same=lambda x:x
        order=range(1,len(h)+1)
        exact=find(same,order)
        near=find(loose,order)
        oldlag=find(same,(16,8))
        assert oldlag==(native[j]['lag'] if j in native else None)
        prior_statement=(row['seen'][limits[c-1]:start] if c else prior[-(stop-start):])
        truth=(len(old) if old==written[start:stop] and len(old)<=len(h) and
               all(prior_statement) and all(row['seen'][start:j]) and all(len(w)==1 for w in old) else None)
        if truth:assert truth==exact
        r=dict(id=row['id'],slot=gate['i'],event=j,cycle=c,n=stop-start,depth=len(h),true=truth,
               signature=exact,loose=near,native=oldlag)
        result.append(r)
        if not near:continue
        xs=[e['x'] for e in h]
        z,g=gate['logits'],gate['noise']
        def score(d):
            t=p.marginal.tilted(z,d)
            draw=p.marginal.tilted([a+b for a,b in zip(z,g)],d)
            return max(range(3),key=draw.__getitem__),p.marginal.switch_probability(z,t)
        d=p.memory.correction(xs,near)
        choice,mass=score(d)
        assert score(0)[0]==gate['baseline']
        if oldlag:
            assert d==native[j]['delta'] and choice==native[j]['choice']
            assert native.pop(j)['cue']==int(h[-oldlag]['x'][0]+.5)
        r.update(delta=d,choice=choice,baseline=gate['baseline'],switch=choice!=gate['baseline'],mass=mass)
        if truth:
            assert d==p.memory.correction(xs,truth)
            for tag in ('recent','cue-muted','timing'):
                alt=p.net.score(xs,truth,tag)
                r[tag]=dict(delta=alt,choice=score(alt)[0],
                   switch_mass=p.marginal.switch_probability(p.marginal.tilted(z,d),p.marginal.tilted(z,alt)))
    assert not native,(row['id'],native)
    return result

def tally(sites):
    selected=[r for r in sites if r['true']]
    total=dict(gates=len(sites),same=len(selected),jobs=len({r['id'] for r in selected}),
          exact=sum(bool(r['signature']) for r in sites),loose=sum(bool(r['loose']) for r in sites),
          wrong_nearest=sum(bool(r['loose']) and r['loose']!=r['true'] for r in sites),
          false_new=sum(bool(r['loose']) and not r['true'] for r in sites),
          legacy=sum(bool(r['native']) for r in sites),expected=round(sum(r['mass'] for r in selected),5),
          changes=sum(r['switch'] for r in selected),muted_different=sum(r['choice']!=r['cue-muted']['choice'] for r in selected),
          muted_expected=round(sum(r['cue-muted']['switch_mass'] for r in selected),5),
          timing_different=sum(r['choice']!=r['timing']['choice'] for r in selected),
          recent_different=sum(r['choice']!=r['recent']['choice'] for r in selected))
    return total

def main(partial):
    p.begin()
    index=[k for k,cfg in p.requests()]
    jobs,absent={},[]
    for name in index:
        file=p.OUT/(name+'.json')
        if not file.exists():
            absent.append(name);continue
        jobs[name]=p.read(file)
    failures={k:r['error'] for k,r in jobs.items() if 'error' in r}
    groups=defaultdict(list)
    allsites=[]
    for label,r in jobs.items():
        if label in failures:continue
        sites=analyze(r)
        groups[r['limits'][1]].append((r,sites))
        allsites.extend(sites)
    out=dict(player=p.ZIP,inputs=p.PINS,requests=len(index),errors=failures,observed=len(jobs),
             native_status=Counter(r.get('native') or '-' for r in jobs.values()),all=tally(allsites),lengths={})
    for n,items in sorted(groups.items()):
        sites=[s for r,ss in items for s in ss]
        out['lengths'][n]=dict(readings=len(items),scores=len({r['cfg']['text'] for r,ss in items}),
              written_positions=sum(r['end']-n for r,_ in items),**tally(sites))
    out['panels']={part:dict(readings=sum(k.startswith(part) for k in jobs),
                         **tally([s for s in allsites if s['id'].startswith(part)])) for part in ['50','48','38','42','30']}
    expanded=[s for s in allsites if not s['native']]
    out['extension']=tally(expanded)
    candidate=[s for s in expanded if s['n'] in (*range(5,8),*range(9,16)) and s['depth']>=8]
    out['candidate_051']=dict(**tally(candidate),sites=[s for s in candidate if s['true']])
    out['candidate_requests']=sum(r['limits'][1] in (*range(5,8),*range(9,16)) for r in jobs.values() if 'error' not in r)
    out['bad_nearest_examples']=[{k:s[k] for k in ('id','event','true','native','loose')}
          for s in allsites if s['loose'] and s['true']!=s['loose']][:12]
    out['with_eight_history']=tally([s for s in expanded if s['depth']>=8])
    out['outside_recent']=tally([s for s in expanded if s['n']>4])
    out['outside_recent_with_eight_history']=tally([s for s in expanded if s['n']>4 and s['depth']>=8])
    out['projected_changes']=[r for r in expanded if r['true'] and r['switch']]
    out['different_labels']=sum(bool(r['native']) and r['native']!=r['true'] for r in allsites)
    print(len(index),len(jobs),len(failures),out['extension'])
    for n,stat in out['lengths'].items():print(n,stat)
    if partial:return
    assert not absent
    folded=[]
    for name,cfg in p.requests():
        if not name.startswith('42-') or len(cfg['text'].replace('|','').split())!=8:continue
        shorter=p.read(p.OUT/f'fold-{name}.json')
        assert 'error' not in shorter
        assert [[loose(s) for s in w] for w in shorter['written']]==[[loose(s) for s in w] for w in jobs[name]['written']]
        folded.extend(analyze(shorter))
    out['unmarked_repetition']=dict(requests=24,**tally(folded),
         false_switch=sum(s.get('switch',False) for s in folded),
         false_expected=round(sum(s.get('mass',0.) for s in folded),5))
    extra=[p.read(p.OUT/(tag+'.json')) for tag,_ in six.tasks()]
    assert all('error' not in r for r in extra)
    additional=[s for r in extra for s in analyze(r)]
    out['six_event_diagnostic']=dict(requests=len(extra),**tally(additional),
          depth_eight=tally([s for s in additional if s['depth']>=8]),
          projected_changes=[s for s in additional if s['true'] and s['switch']])
    stream=p.read(p.OUT/'streams.json')
    for mode in ['same','changed']:
        rows=[]
        for k,v in stream.items():
            w=[s for q in v['jobs'] for s in q['written']]
            rows.extend(analyze(dict(v[mode],id=k),w))
        out['stream_'+mode]=dict(requests=len(stream),status=Counter(v[mode]['native'] for v in stream.values()),**tally(rows))
    curves=[]
    for k,s in stream.items():
        if not k.endswith('-stroke'):continue
        plain=stream[k[:-6]+'plain']
        prior=s['same']['prior'];base=plain['same']['prior']
        changes=[i for i,(r,t) in enumerate(zip(base,prior,strict=True)) if r!=t]
        assert changes==[1]
        curves.append(dict(id=k,activity=changes,lag=len(prior),choice=[x['same']['offers'][0]['choice'] for x in [plain,s]],
                      different=plain['same']['delivered']!=s['same']['delivered']))
    out['streams']=curves
    out['stream_cases']=[dict(id=k,text=v['changed']['text'],kept=v['jobs'][-1]['limits'][1],
        reference=v['same']['native'],after=v['changed']['native'],lag=v['changed']['offers'][0]['lag'])
        for k,v in stream.items()]
    gesture=p.read(p.OUT/'gestures.json')
    out['gestures']=dict(requests=len(gesture),played=sum(g['status']=='explicit' for g in gesture),
                         changed=sum(bool(g['changed']) for g in gesture),
                         affected=[g for g in gesture if g['affected']])
    (p.OUT/'sites.json').write_text(p.dump(allsites)+'\n')
    (p.D/'results.json').write_text(json.dumps(out,indent=1)+'\n')

if __name__=='__main__':main('--partial' in sys.argv)
