"""Count observations and *screened* opportunities. No fitting, solving or insertion."""
from collections import defaultdict,Counter
from pathlib import Path
import gzip,hashlib,json,os,sys

for name in ('OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[name]='1'
HERE=Path(__file__).resolve().parent
PRE=HERE.parents[1]
LOCAL=PRE.parent/'local'
PLAYER=LOCAL/'round046/player-6c38808a3485'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def pinned(path,digest):
    raw=path.read_bytes()
    assert sha(raw)==digest,path
    return raw


def evidence():
    splits=json.loads(pinned(PRE/'round031/evidence/counts.json',
        '0f12a1d0dc16ea7c7176d171edd087aee262d9264a1572da24d5566fd0d7ad9b'))['splits']
    train=splits['keyboard_train']['scarlatti_sonatas']
    data=gzip.decompress((LOCAL/'round027/bass/events.jsonl.gz').read_bytes())
    assert sha(data)=='99ee94fd9dbd57e4b6f8fd33f4c880e3e155063eb25640ecdf0919bb46b7d4c7'
    rows=[r for r in map(json.loads,data.splitlines()) if r['fold']=='train']
    assert len(rows)==55183
    def key(r):return r['file'],r['x']['duration']
    def describe(rs):
        plain=Counter(key(r) for r in rs if r['label']=='plain')
        signs=[r for r in rs if r['label']=='mordent']
        matched=[r for r in signs if plain[key(r)]]
        def count(xs):
            return [len(xs),len({r['group'] for r in xs})]
        return dict(hosts=count(rs),any_sign=count([r for r in rs if r['label']!='plain']),
                    single_mordent=count(signs),matched=count(matched),
                    mordent_groups=Counter(r['group'] for r in signs),
                    matched_files=len({r['file'] for r in matched}),
                    unique_plain_hosts=sum(plain[k] for k in set(map(key,matched))))
    def strict(x):
        m=x['bass']
        return (48<=m<=64 and .5<=x['duration']<=1.5 and all(
            x[k] is not None and 35<=x[k]<=64 and abs(x[k]-m)>1 for k in ('prev','nxt')))
    usable=[r for r in rows if r['group']!='BWV906' and
            (r['file'].startswith('pdmx/') or r['group'] in train)]
    subset=[r for r in usable if strict(r['x'])]
    space=[r for r in subset if (r['u']['gap'] is None or r['u']['gap']>=9) and not r['u']['inside']]
    active=[r for r in space if r['u']['start'] or r['u']['held']]
    return dict(original=describe(rows),quarantined=describe(usable),strict=describe(subset),
                upper_space=describe(space),upper_present=describe(active))


def static():
    pinned(PRE/'round045/inventory.py','384d14ad0f074e18459e6a893a7049262fd65908bbab5303d6ab5483c050e445')
    sys.path.insert(0,str(PRE/'round045'))
    import inventory
    doc=json.loads((PLAYER/'r046/manifest.json').read_bytes())
    assert sha(json.dumps(doc['files'],sort_keys=True).encode())==doc['sha256']
    assert PLAYER.name=='player-'+doc['sha256'][:12]
    for name,pin in doc['files'].items():pinned(PLAYER/name,pin)
    sys.path.insert(0,str(PLAYER))
    import figures,keyaudit
    from r024.bank import safe24
    from r024.voices import voices24
    assert 'reader' not in sys.modules

    def motion(group,p,raw):
        decoded,tempo,ppq=keyaudit.decode(raw)
        assert ppq==960
        notes=sorted((round(a['on']*960),round(a['end']*960),a['m'],
                      0 if a['bass'] else 1 if a['hand']=='L' else 2) for a in p['actions'])
        assert decoded==notes
        left=[n for n in notes if n[-1]!=2]
        fingers=[(a['tick'],a['end'],a['pitch'],a['track']) for a in p['fingering']['assignments']
                 if a['track']!=2]
        assert sorted(fingers)==left
        group['readings']+=1
        group['events']+=len(p['bass'])
        extras=[a for a in p['actions'] if a['hand']=='L' and not a['bass']]
        group['readings_with_extras']+=bool(extras)
        group['principals']+=sum(a[3]==0 for a in left)
        by=defaultdict(list)
        for a in p['actions']:
            if a['hand']=='L':by[a['event']].append((a['on'],a['end'],a['m']))
        for a in extras:
            group[a['kind']]+=1
            group['octaves']+=abs(a['m']-p['bass'][a['event']][0])==12
            group['extra_on_last']+=a['event']==len(p['bass'])-1
            group['extra_above']+=a['m']>p['bass'][a['event']][0]
            group['extra_'+p['instrument']]+=1
        for part in by.values():
            part.sort()
            for (a,b,m),(d,e,n),(g,h,r) in zip(part,part[1:],part[2:]):
                if b<=d and e<=g and m==r and abs(n-m) in (1,2):
                    group['lower_return' if n<m else 'upper_return']+=1
        assignments=[r for r in p['fingering']['assignments'] if r['track']!=2]
        return left,assignments,tempo

    def screen(p):
        tr=p['round024']
        assert tr['mode'] in ('cadence','reference') and not tr['remembered']['request']
        assert not ('strokes24' in tr or 'pince' in tr)
        protected={i for a,b,*_ in p['counterpoint']['required_motion'] for i in (a,b)}
        protected.update(i for a,*_ in voices24._obligations(p['structure']) for i in (a,a+1))
        targets={r['event'] for r in tr['details']['approaches']}
        protected.update(i for i,s in enumerate(p['structure'])
                         if s['event'] in targets or s['event']+1 in targets)
        slots=figures.read(p['expanded'],p['sig'],p['meter'])['slots']
        assert len(slots)==len(p['structure'])
        for i,s in enumerate(slots):
            if s.part:continue
            e=s.event
            assert p['structure'][i]['event']==e
            if p['instrument']!='harpsichord':reason='instrument'
            elif e in (0,len(p['bass'])-1):reason='boundary'
            elif i in protected:reason='obligation'
            elif i in tr['omit']:reason='suppressed'
            else:
                _,reason=safe24.opportunity(p,e,s,lambda *args:None)
            role=next((label for d,label in ((0,'arrival'),(1,'approach'),(2,'earlier'))
                       if e+d in targets),'other')
            yield e,role,reason or 'screened'

    groups={k:Counter(lower_return=0,upper_return=0) for k in ('source','final')}
    filters,roles,counts=Counter(),defaultdict(Counter),Counter()
    per=defaultdict(Counter)
    shapes,valid,positions=set(),set(),set()
    total=Counter()
    hist=Counter()
    early_shapes=set()
    onsets=Counter()
    conditions=defaultdict(set)
    overlap=defaultdict(set)
    for item in inventory.pairs():
        p=item['final']
        (old,old_hand,old_tempo),(new,new_hand,new_tempo)=(
            motion(groups[k],item[k],item[k+'_midi']) for k in ('source','final'))
        total['changed_lower_rows']+=old!=new
        total['changed_lower_assignments']+=old_hand!=new_hand
        total['changed_tempo']+=old_tempo!=new_tempo
        total['changed_attack_pitch_tick']+=[(a,m,h) for a,b,m,h in old]!=[(a,m,h) for a,b,m,h in new]
        total['changed_midi']+=item['source_midi']!=item['final_midi']
        shape=inventory.shape(p)
        shapes.add(shape)
        panel=item['panel']
        overlap[shape].add(panel)
        seen=per[panel]
        seen['readings']+=1
        seen[p['instrument']]+=1
        eligible=[]
        for e,role,reason in screen(p):
            filters[reason]+=1
            roles[role][reason]+=1
            seen['events']+=1
            if reason=='screened':
                eligible.append(e)
                valid.add(shape)
                slot,=[t for t in p['structure'] if t['event']==e and t['part']==0]
                assert slot['local']==e%len(shape)
                positions.add((shape,e%len(shape)))
                if role=='earlier':early_shapes.add((shape,e%len(shape)))
                m,_,d,_=p['bass'][e]
                x=(m,d,p['bass'][e-1][0],p['bass'][e+1][0])
                conditions[x].add((shape,e%len(shape)))
                onsets[d]+=1
                seen['screened']+=1
                counts[p['round024']['school']]+=1
                assert role not in ('arrival','approach')
        if p['instrument']=='harpsichord':hist[len(eligible)]+=1
        seen['with_choice']+=bool(eligible)
        seen['multiple']+=len(eligible)>1
        seen['multiple_same_duration']+=len(eligible)>len({p['bass'][e][2] for e in eligible})
        seen['multiple_positions']+=len(set(e%len(shape) for e in eligible))>1
    assert 'reader' not in sys.modules
    assert groups['source']['readings']==groups['final']['readings']==384
    assert sum(filters.values())==groups['final']['events']
    return dict(motion=groups,paired=total,panels=per,filters=filters,by_role=roles,
                harpsichord_options=hist,screened_by_school=counts,shapes=len(shapes),
                multi_panel_shapes=sum(len(p)>1 for p in overlap.values()),
                screened_shapes=len(valid),screened_positions=len(positions),
                earlier_positions=len(early_shapes),contexts=len(conditions),duration=onsets)


if __name__=='__main__':
    assert __debug__ and sys.dont_write_bytecode
    print(json.dumps(dict(written=evidence(),readings=static()),sort_keys=True,indent=2))
