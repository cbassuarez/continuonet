"""Written cadence contrasts and separate performance census, without inference or fitting."""
from collections import Counter, defaultdict
from statistics import mean, median
from zipfile import ZipFile
from pathlib import Path
import json

import numpy as np
from fit import ROOT, SPECIAL, SEED, archive, save, digest
from cadence_sources import PPQ, dcml, table, ticks, Skip
from cadence_source_tonal import keys
from divisions.contrast.compare import window, position

DIV = ROOT/'local/specials/divisions'


def op04(counts):
    with ZipFile(archive('corelli')) as z:
        root=z.namelist()[0]
        for f in sorted(z.namelist()):
            if not f.startswith(root+'harmonies/op04') or not f.endswith('.harmonies.tsv'):
                continue
            name=Path(f).name.removesuffix('.harmonies.tsv')
            try:
                bass,parts,_=dcml(z.read(root+'notes/'+name+'.notes.tsv'),'corelli',counts)
            except Skip:
                counts['skip movement']+=1
                continue
            loc={a.on:i for i,a in enumerate(bass)}
            harmony=list(table(z.read(f)))
            times=[ticks(h['quarterbeats_all_endings']) for h in harmony]
            dup=Counter(times)
            for j,h in enumerate(harmony):
                kind=position(h)
                if not kind:
                    continue
                t=times[j]
                index=loc.get(t)
                _,home,_,_=keys(h)
                if (dup[t]!=1 or not index or bass[index-1].end!=t or
                        bass[index].midi%12!=(home+7*int(h['root']))%12):
                    counts['unaligned']+=1
                    continue
                a,b=bass[index-1:index+1]
                after=None
                if (b.end-t>=PPQ and (j+1==len(times) or times[j+1]-t>=PPQ)
                        and float(h['duration_qb'] or 0)>=1):
                    after=window(parts,bass,index,1,True)
                yield dict(work='corelli/'+name[:7],movement=name,quality=h['chord_type'],kind=kind,
                           duration=(t-a.on)/PPQ,descending_mi=b.midi-a.midi==b.step-a.step==-1,
                           one=window(parts,bass,index,1,False),two=window(parts,bass,index,2,False),
                           after=after)


def contrast(rows,feature,arm):
    sets=defaultdict(lambda:defaultdict(list))
    side=feature if feature in ('two','after') else 'one'
    for r in rows:
        a='local-'+r['quality'] if r['kind']=='localV' else r['kind']
        if a not in (arm,'tonic') or not r[side]:
            continue
        if feature=='down' and a!='tonic' and not r['descending_mi']:
            continue
        paths=[curve['attacks'] for key,curve in r[side]['curves'].items()
               if (not feature.startswith('staff') or key.startswith(feature+'.'))
               and (feature!='held' or curve['sounding'][0]<0)
               and (feature!='fresh' or curve['sounding'][0]==0)]
        if paths:
            cell=(r['work'],r['movement'],r['duration'] if feature=='duration' else None)
            sets[cell][a].append(mean(int(v>=2) for v in paths) if feature=='burst' else
                                 mean(paths)/(2 if feature=='two' else 1))
    moves=defaultdict(list)
    left=right=0
    for (work,mov,d),pair in sets.items():
        if not pair[arm] or not pair['tonic']:
            continue
        left+=len(pair[arm])
        right+=len(pair['tonic'])
        moves[work,mov].append([mean(pair[arm]),mean(pair['tonic'])])
    works=defaultdict(list)
    for (work,mov),values in moves.items():
        works[work].append(np.mean(values,axis=0))
    if not works:
        return dict(groups=0)
    vals=np.array([np.mean(v,axis=0) for v in works.values()])
    delta=vals[:,0]-vals[:,1]
    samples=np.random.default_rng(SEED).choice(delta,(3000,len(delta))).mean(axis=1)
    return dict(groups=len(works),movements=len(moves),positions=[left,right],
                mean=vals.mean(axis=0).round(6).tolist(),delta=round(float(delta.mean()),6),
                interval=np.percentile(samples,[2.5,97.5]).round(6).tolist() if len(works)>=3 else None,
                higher=int((delta>1.e-8).sum()),lower=int((delta< -1.e-8).sum()),
                by_work=dict(zip(works,delta.round(6).tolist())))


def score():
    sources=json.loads((SPECIAL/'divisions/contrast/results.json').read_text())['sha256']
    results={}
    keys=('one','duration','staff1','staff2','burst','down','two','after')
    for group in ('op01','op03','op04'):
        c=Counter()
        if group=='op04':
            rows=list(op04(c))
        else:
            path=DIV/'contrast'/(group+'.jsonl')
            assert digest(path)==sources[path.name]
            with path.open() as f:
                rows=list(map(json.loads,f))
        results[group]=dict(counts=Counter(r['kind']+'-'+r['quality'] for r in rows),skips=c,
            HC={k:contrast(rows,k,'HC') for k in keys},
            exploratory={k:contrast(rows,k,'HC') for k in ('held','fresh')},
            local={a:{k:contrast(rows,k,'local-'+a) for k in ('one','after')} for a in ('M','m')})
        print(group,results[group]['counts'],{k:v.get('delta') for k,v in results[group]['HC'].items()})
    results['replicated']=[k for k in keys if all(v['HC'][k]['groups']>=5 and v['HC'][k]['interval'][0]>0
                                                  for v in results.values())]
    return results


def performance():
    path=ROOT/'local/rhythm/micro-05/performance/cells.jsonl'
    assert digest(path)=='f1c8b110225027a091f315f7f8b1d6b69f0de8f2bb3b4a79abab0c502368da03'
    report=dict(cells=digest(path))
    strata=defaultdict(list)
    with path.open() as f:
        for r in map(json.loads,f):
            if r['multi']:
                continue
            movement=r['bass_motion']
            direction='rising' if movement>0 else 'falling' if movement<0 else 'same'
            duration='short' if r['written']<1 else 'quarter' if r['written']==1 else 'long'
            for key in ('all','work'+str(r['work']),direction+'_'+duration):
                strata[key].append(r)
    def summary(rows):
        hits=[x for x in rows if x['mobile']]
        starts=[]
        lengths=[]
        families=Counter()
        for r in hits:
            events=[v for v in r['events'] if 'mobile' in v['labels']]
            first=min(events,key=lambda v:min(v['on']))
            starts.append((min(first['on'])-r['on'])/r['seconds'])
            lengths.append(len(first['on']))
            families[first['kind']]+=1
        return dict(n=len(rows),hits=len(hits),players=len({r['player'] for r in hits}),
                    sites=len({(r['work'],r['position']) for r in rows}),
                    hit_sites=len({(r['work'],r['position']) for r in hits}),
                    first_family=families,late=sum(x>=.5 for x in starts),
                    median_start=round(median(starts),5) if starts else None,
                    median_attacks=median(lengths) if lengths else None)
    report['mobile']={key:summary(rows) for key,rows in strata.items()}
    contacts=DIV/'performance/contacts.jsonl'
    pins=json.loads((SPECIAL/'divisions/performance/observations.json').read_text())
    report['contacts']=digest(contacts)
    assert report['contacts']==pins['rows_sha256']
    with contacts.open() as f:
        keys=list(map(json.loads,f))
    contrasts=report['possible_fifths']={}
    for w,tonic,fifth in ((1,128,141),(2,92,58)):
        contrasts[w]={}
        for key in ('event','next_event'):
            paired=defaultdict(dict)
            for r in keys:
                if r['work']==w and r[key] in (tonic,fifth):
                    paired[r['player'],r['take']][r[key]]=r
            pairs=[(v[fifth],v[tonic]) for v in paired.values() if len(v)==2]
            def counts(pairs):
                return dict(n=len(pairs),hits=[sum(r['attacks']>0 for r in arm) for arm in zip(*pairs)],
                            attacks=[sum(r['attacks'] for r in arm) for arm in zip(*pairs)],
                            runs=[sum(bool(r['fast_runs']) for r in arm) for arm in zip(*pairs)],
                            hit_players=[len({r['player'] for r in arm if r['attacks']}) for arm in zip(*pairs)],
                            lengths=[sorted(set(r['written_quarters'] for r in arm)) for arm in zip(*pairs)])
            contrasts[w]['arrival' if key=='event' else 'before']=dict(
                all=counts(pairs),manual=counts([pair for pair in pairs if all(r['manual_bass'] for r in pair)]))
    print('ACoRD',report['mobile']['all'],contrasts)
    return report


if __name__=='__main__':
    save('contrasts.json',dict(score=score(),recordings=performance()))
