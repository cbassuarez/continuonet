"""A paired hand replay and title alias checks on the existing player."""
from collections import Counter,defaultdict
import json
from pathlib import Path
import sys
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import emitted as e


def realize(seed,label,constrained):
    cfg=e.instruction('C','3/4',seed,label)
    ledgers=[]
    original=e.reader.performance
    def capture(p):
        q=original(p)
        ledgers.append(q)
        return q
    with patch.object(e.reader,'performance',capture):
        info,midi=e.measure(cfg,constrained)
    q,=ledgers
    exposed=Counter(c['slot']%3+1 for c in q['contacts']
                    if c['track']==2 and c['slot']<24 and 'ornament' in c['line']['roles'])
    # A soft guide or line-role inference can include obligatory resolution.
    # Enforce the actual player's optional-action contract independently.
    omitted=set(cfg.get('rh_options',{}).get('omit',[]))
    assert all(c['kind'] in ('place','resolution','spread') for c in q['contacts']
               if c['track']==2 and c['slot'] in omitted)
    info['ornament_by_written_pulse']=exposed
    return info,midi,q


def freeze(q):
    import grips04
    original=grips04.choose
    left=defaultdict(list)
    for c in q['contacts']:
        if c['hand']=='L':
            left[c['slot']].append((c['start'],c['stop'],c['pitch'],'L',c['kind'],True))
    def choose(p,i,events,quiet):
        return [n for n in original(p,i,events,quiet) if n[3]!='L']+left[i]
    return patch.object(grips04,'choose',choose)


def brief(items):
    return {label:{k:r[0][k] for k in ('sha256','style','upper_count','ornaments','ornament_by_written_pulse')}
            for label,r in items.items()}


def manual(seed):
    base=realize(seed,'unspecified',True)
    row={'seed':seed,'reference':base[0]['sha256']}
    good={}
    declines={}
    with freeze(base[2]):
        sham=realize(seed,'unspecified',True)
        if sham[1]!=base[1]:
            return dict(row,passed=False,declines={'sham':'MIDI changed'}),{}
        for k in (1,2,3):
            try:
                arm=realize(seed,k,True)
            except e.reader.NoReading as exc:
                declines[str(k)]=str(exc)[-460:]
                continue
            changed=[key for key in ('score','clock','bass','left_support','registration')
                     if base[0]['hashes'][key]!=arm[0]['hashes'][key]]
            if changed:
                declines[str(k)]=changed
            else:
                good[k]=arm
    passed=len({item[0]['hashes']['upper'] for item in good.values()})==3
    return dict(row,passed=passed,declines=declines,arms=brief(good)),good


def compare(arms):
    result=brief(arms)
    base=arms['passacaille']
    def attacks(item):
        return {(n['start'],n['pitch']) for n in item[2]['contacts'] if n['track']==2}
    ref=attacks(base)
    for label,row in arms.items():
        notes=attacks(row)
        result[label].update(gained=len(notes-ref),lost=len(ref-notes),
             first_change=min((t for t,p in notes^ref),default=None),
             preserved={k:row[0]['hashes'][k]==base[0]['hashes'][k]
                        for k in ('bass','left_support','clock','score','grips')})
    return result


def main():
    e.load()
    rows=[json.loads(s) for s in (e.OUTPUT/'readings.jsonl').read_text().splitlines()]
    assert len(rows)==112
    cases=[r for r in rows if r['source']=='C' and r['meter']=='3/4' and not r['manual'] and 'unique' in r]
    fixed=next(r for r in cases if r['controlled'] and r['unique']['upper']==2
               and r['unique']['left_support']==r['unique']['bass']==1)
    natural=next(r for r in cases if not r['controlled'] and r['unique']['upper']==3)
    contrasts={}
    for row in (fixed,natural):
        for controlled in (True,False):
            seed=row['seed']
            sample,=[s for s in cases if s['controlled']==controlled and s['seed']==seed]
            arms={k:realize(seed,k,controlled) for k in e.LABELS}
            assert all(item[0]['sha256']==sample['readings'][k]['sha256'] for k,item in arms.items())
            contrasts[str(seed)+(' fixed' if controlled else ' natural')]=compare(arms)
            if seed==fixed['seed'] and controlled:
                for name in ('passacaglia','siciliana','ciaccona'):
                    assert realize(seed,name,True)[1]==arms['unspecified'][1],name
            if seed==natural['seed'] and not controlled:
                for name in e.LABELS[1:]:
                    (e.OUTPUT/('label-'+name+'.mid')).write_bytes(arms[name][1])
    matched=[]
    example=None
    for seed in e.SEEDS:
        row,arms=manual(seed)
        matched.append(row)
        print(seed,row['passed'],row['declines'],e.trim(),flush=True)
        if row['passed'] and example is None:
            example=seed
            for k,v in arms.items():
                (e.OUTPUT/('matched-pulse'+str(k)+'.mid')).write_bytes(v[1])
    totals={}
    for controlled,mode in ((True,'fixed'),(False,'natural')):
        for manual_mask,group in ((False,'labels'),(True,'manual')):
            cohort=[r for r in rows if r['controlled']==controlled and r['manual']==manual_mask]
            totals[mode+' '+group]=e.summary(cohort)
    report=dict(sha256=e.PIN,totals=totals,contrasts=contrasts,manual=matched,example=example)
    (e.HERE/'contrast.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')


if __name__=='__main__':
    main()
