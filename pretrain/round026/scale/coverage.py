"""Rebuild coverage denominators from immutable local records. No musical material exported."""
from collections import Counter, defaultdict
from fractions import Fraction
import gc
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from weights import ROOT,LOCAL,PLAYER,HERE,PACKS,members,table

PRE=ROOT/'pretrain'
EARLIER=LOCAL/'pretrain'
SPLITS=['train','dev','test']
PINS={}


def pin(path):
    with path.open('rb') as f:
        h=sha256()
        for block in iter(lambda:f.read(1<<18),b''):
            h.update(block)
    PINS[path.relative_to(ROOT).as_posix()]=h.hexdigest()
    return h.hexdigest()


def read(path):
    pin(path)
    with (gzip.open(path) if path.suffix=='.gz' else path.open('rb')) as f:
        return json.load(f)


def source(path):
    return read(PRE/('round0'+path+'.json'))


def model(stem):
    return read(PLAYER/(stem+'.json'))


def exposure():
    period=model('PERIOD-CREDITS')
    train=[q for q in period['scores'] if q['split']=='train']
    period_summary=dict(files=len(train),file_hashes=len({q['sha256'] for q in train}),
        groups=len({(q['archive'],q['group']) for q in train}),windows=sum(q['n_windows'] for q in train),
        lines=period['training_census']['total']['lines'],templates=model('models/period_lines')['evidence']['templates'])
    earlier=defaultdict(set)
    for q in period['scores']:
        earlier[q['split']].add(q['archive']+'/'+q['file'])
    assert len(set.union(*earlier.values()))==sum(map(len,earlier.values()))
    probe_files={}
    probe_groups={}
    probe={}
    for fold in SPLITS:
        rows=read(EARLIER/f'round-021/checks/voices-{fold}.json.gz')
        probe_files[fold]={v['path'] for v in rows}
        probe_groups[fold]={v['work'] for v in rows}
        probe[fold]=dict(files=len(probe_files[fold]),groups=len(probe_groups[fold]),
            rows=len(rows),kinds=Counter(q['kind'] for q in rows),
            overlap_period_train_files=len(probe_files[fold]&earlier['train']))
        del rows
    for split in [probe_files,probe_groups]:
        assert len(set.union(*split.values()))==sum(map(len,split.values()))
    evidence=read(EARLIER/'round-021/checks/satb.json.gz')
    written={}
    for target in ('9-8','9'):
        rows=[v for v in evidence if v['target']==target]
        written[target]=dict(rows=len(rows),scores=len({q['name'] for q in rows}),
            hits=sum(bool(v['hits']) for v in rows),held_inside=sum(any(h['over_change'] and h['held']
                 and h['when']=='inside' for h in v['hits']) for v in rows))
    satb=read(EARLIER/'round-021/checks/satb-summary.json')['9-8']
    assert written['9-8']['held_inside']==satb['when']['held-inside']
    folds=read(PRE/'specials/work-splits.json')
    old=source('22/cadence/checks')
    moving=source('24/ornament/metrics')
    assert old['split']==moving['inputs']['split']==pin(PRE/'specials/work-splits.json')
    catalog=dict(frescobaldi='frescobaldi_fiori_musicali',monteverdi='monteverdi_madrigals',
                 schutz='kleine_geistliche_konzerte')
    bygroup=defaultdict(set)
    counts=defaultdict(Counter)
    active=defaultdict(set)
    for stem in ('other','rows'):
        path=LOCAL/('specials/cadence-data/'+stem+'.jsonl')
        expected=old['inputs'][stem]
        assert pin(path)==expected['sha256']==moving['inputs'][stem]
        for line in path.open():
            row=json.loads(line)
            fold=folds[row['work']]
            corpus=row['corpus']
            file=catalog.get(corpus,corpus)+'/'+row['source']
            a,b=row['bass']
            down=b-a==-1 and row['bass_steps']==-1
            for i,(x,y) in enumerate(row['upper']):
                if row['meter'] is None or row['beat'] is None or not row['continuous'][i] or x<=a or y<=b:
                    continue
                bygroup[row['work']].add(file)
                counts[fold][stem]+=1
                counts[fold]['descending']+=int(down)
                if down:
                    active[fold,'descending'].add(row['work'])
                for key,condition in [('sixth',down and (x-a)%12==9 and y-x==2),
                                        ('third',down and (x-a)%12==4 and y-x in (-1,-2))]:
                    counts[fold][key]+=int(condition)
                    if condition:
                        active[fold,key].add(row['work'])
    result={}
    for fold in SPLITS:
        c=counts[fold]
        g={k for k,v in folds.items() if v==fold}
        files=set().union(*(bygroup[w] for w in g))
        actual=moving['metrics'][fold]['active']
        fine=old['inputs']['rows']['groups'][fold]
        assert (c['rows'],c['descending'],c['sixth'],c['third'])==(fine['observations'],fine['descending'],fine['mi'],fine['third'])
        assert c['other']==old['inputs']['other']['groups'][fold]['observations']
        assert c['other']+c['rows']==actual['n'] and len(g)==actual['works']
        overlap=earlier['train']|probe_files['train']
        if fold in old:
            assert len(active[fold,'descending'])==old[fold]['descending']['works']
        result[fold]=dict(groups=len(g),files=len(files),earlier_R008_train_paths=len(files & earlier['train']),
            earlier_R021_probe_train_paths=len(files & probe_files['train']),
            earlier_R021_probe_train_keys=len(g & probe_groups['train']),
            groups_matching_R008_train_paths=sum(bool(bygroup[w]&earlier['train']) for w in g),
            groups_matching_R021_probe_train_paths=sum(bool(bygroup[w]&probe_files['train']) for w in g),
            groups_with_no_matching_train_path=sum(not bygroup[w]&overlap for w in g),
            descending_groups=len(active[fold,'descending']),
            sixth_groups=len(active[fold,'sixth']),third_groups=len(active[fold,'third']),
            counts=c,R024_active=actual['positive'],R024_pairs=moving['metrics'][fold]['voice']['n'])
    scale=source('22/scale/results')
    assert scale['split']==old['split']
    widths={}
    for groups in (3,25,247):
        for width,budget in [(20,'base'),(200,'base'),(2000,'base'),(20,'duplicate')]:
            runs=[v for v in scale['runs'].values() if (v['works'],v['hidden'],v['control'])==(groups,width,budget)]
            if runs:
                assert len(runs)==2
                widths[f'{groups}/{width}/{budget}']=dict(coefficients=runs[0]['params'],
                    loss_mean=round(sum(v['loss'] for v in runs)/2,6))
    return dict(period_R008=period_summary,voices_R021=probe,satb_R021=written,S01_R022_R024=result,scaling_R022=widths)


def vocab():
    banks={}
    steps={}
    rhythms={}
    for modelname,selector in [('division12',None),('scale13','paths'),('flourish11','shapes')]:
        obj=model('models/'+modelname)
        all_rows=obj[selector] if selector else obj
        rows=[r for r in all_rows if not r.get('reflected')]
        steps[modelname]={tuple(q['steps']) for q in rows}
        rhythms[modelname]={(tuple(q['steps']),tuple(Fraction(t,sum(ts)) for t in ts))
                             for q in rows for ts in [q.get('written_ticks',q.get('ticks'))]}
        banks[modelname]=dict(stored=len(all_rows),reflected=len(all_rows)-len(rows),
            signed_patterns=len(steps[modelname]),with_relative_timing=len(rhythms[modelname]),
            donor_tags=len({q.get('score',q.get('source'))[0] for q in rows}))
    banks['union_no_reflections']=dict(signed_patterns=len(set.union(*steps.values())),
        with_relative_timing=len(set.union(*rhythms.values())),all_three_patterns=len(set.intersection(*steps.values())))
    rules=model('rules09')['corpus']
    banks['rules09']=dict(rows=len(rules),books=Counter(r['book'] for r in rules),
         by_use=Counter(r['purpose'] for r in rules),id_count=len({r['id'] for r in rules}),
         paths=len({tuple(r['path']+r['tail']) for r in rules}))
    banks['contours04']=len(model('contours04'))
    banks['gestures04']={key:sum(map(len,v)) for key,v in model('gestures').items() if isinstance(v,list)}
    banks['clock01']=sum(len(v) for v in model('timing')['shapes'].values())
    banks['beats15']={k:dict(names=len(v['players']),groups=sum(len(rows) for rows in v['players'].values()))
        for k,v in model('models/beats15').items()}
    bank=model('models/touches')
    refs={tuple(map(int,w['ref'])) for w in bank}
    assert len(refs)==len(bank)
    banks['touches']=dict(rows=len(bank),labels=len({v['y'] for v in bank}),takes=len({u[:3] for u in refs}),
        sites=len({(a,b) for a,_,_,b in refs}))
    del bank
    t=model('models/touch')
    assert {tuple(map(int,v)) for v in t['sources']}=={u[:3] for u in refs}
    banks['touch']=dict(rolls=len(t['rolls']),diminutions=len(t['diminutions']))
    inv=source('22/gesture/inventory')
    assert banks['gestures04']==inv['gestures']['mr04_rows']
    assert banks['clock01']==inv['gestures']['mr01_shapes']
    banks['audio_reports_R022']={k:v for k,v in inv['recordings'].items() if k in
        ('unique_track_hashes','artist_names','training_core','unique_v20_sources','all_core','new_to_project')}
    return banks,refs


def performances(refs):
    old=read(EARLIER/'round-021/checks/acord.json.gz')
    ids={(int(q['place'].split('-')[0]),int(q['player']),int(q['take'])) for q in old}
    opening=source('22/gesture/results')['counts']
    joins=source('22/movement/checks')['data']
    before=source('24/join/fit')['sources']
    later=source('24/join/results')['source']
    practice_doc=source('23/practice/study')
    practice=practice_doc['works']
    reused=source('24/ornament/contrasts')['recordings']
    assert reused['cells']==practice_doc['cells']
    mobile_all=reused['mobile']['all']
    pairs=source('25/pairs/inventory')['support']
    returns=source('25/returns/measurements')['played']
    result={}
    allids=set()
    for fold in SPLITS:
        observations=read(EARLIER/f'round-008/data/{fold}.json.gz')
        ix=[tuple(v['id']) for v in observations]
        assert len(ix)==len(set(ix))
        takes={key[:3] for key in ix}
        works={str(t[0]) for t in takes}
        assert allids.isdisjoint(takes)
        allids.update(takes)
        if fold=='train':
            assert takes=={u[:3] for u in refs}
        players={t[1] for t in takes}
        grips=Counter(v['actual']['label'] for v in observations)
        assert sum(grips.values())==read(EARLIER/f'round-008/{fold}-census.json')['counts']['usable']
        opening_counts=Counter()
        mobile=Counter()
        dyads={}
        for w in works:
            assert opening[w]['takes']==35 and 0<pairs[w]['takes']<=35
            opening_counts.update({k:opening[w].get(k,0) for k in ('compact','up','down','irregular')})
            mobile.update(practice[w]['mobile']['counts'])
            for kind in ('all','inner','free','released'):
                dyads.setdefault(kind,Counter()).update({k:v['n'] for k,v in pairs[w][kind].items()})
        joint=(later if fold=='test' else before[fold])['joint']
        assert sum(joint.values())==joins[fold]['joins']
        data=returns[fold]
        assert data['n']==sum(v['n'] for v in data['lags'].values())
        assert data['pairs']==sum(v['pairs'] for v in data['lags'].values())
        result[fold]=dict(works=sorted(works),players=len(players),takes=len(takes),
            support_R008=dict(n=len(ix),locations=len({(a,b) for a,_,_,b in ix}),
                three=grips[0],two=grips[1],omit5=grips[2]),
            three_key_R022_R025=opening_counts,joins_R022_R024=joint,
            practice_R023=mobile,two_key_R025=dyads,two_key_takes=sum(pairs[w]['takes'] for w in works),
            return_R025=dict(n=data['n'],pairs=data['pairs'],lags={lag:data['lags'].get(lag)
                for lag in ('8','16')}))
    assert ids<=allids
    assert sum(q['practice_R023']['positive'] for q in result.values())==mobile_all['hits']
    assert sum(q['practice_R023']['spans'] for q in result.values())==mobile_all['n']
    assert sum(sum(t['three_key_R022_R025'].values()) for t in result.values())==source('25/opening/metrics')['observed']
    return dict(splits=result,takes=len(allids),players=len({u[1] for u in allids}),mobile_R023_R024=mobile_all,
                ninth_R021=dict(rows=len(old),places=len({x['place'] for x in old}),
                works=len({k[0] for k in ids}),takes=len(ids),players=len({k[1] for k in ids}),
                manual_rows=sum(v['manual'] for v in old)))


def scores():
    result=source('24/bank/inventory')
    dance=source('25/dances/results')
    origin=source('25/dances/sources')
    credits=origin['credits']
    counts=PRE/'round025/dances/counts.gz'
    assert pin(counts)==origin['compressed_sha256']==dance['compressed']
    retained={k:v for k,v in credits.items() if k not in origin['aliases']}
    assert not (set(dance['training'])&set(dance['external']))
    bar=set(model('BAR-CREDITS'))
    def describe(group):
        return dict(groups=len(group),bars=sum(credits[k]['bars'] for k in group),
            meter_membership=Counter(credits[k]['groups'][2]+' '+meter for k in group for meter in credits[k]['meters']),
            reported_unique=sum(credits[k]['unique'] for k in group),attributions=len({credits[k]['groups'][0] for k in group}),
            labels=Counter(credits[k]['groups'][2] for k in group),ids_in_earlier_bar_credits=len(bar&set(group)))
    return dict(keyboard_R024=dict(reviewed=result['files'],kept=result['decisions']['kept'],parts=result['summary']),
        dances_R025=dict(reviewed=len(credits),aliases=len(origin['aliases']),retained=describe(retained),
            training=describe(dance['training']),external=describe(dance['external']),
            portable_exemplars=len(model('r025/dances/dance25')['examples'])))


def instruments():
    manifest=model('instrument/samples')
    refs=manifest['items']
    assert len({v['sha'] for v in refs})==len(refs)
    for version in PACKS:
        original=members(version)[0]
        assert json.loads(original['instrument/samples.json'])==manifest
        del original
    proof=source('24/samples/results')
    assets=proof['inventory']
    assert assets['commit']==manifest['commit']
    roots=Counter(v['label'] for v in refs)
    assert all(len({x['m'] for x in refs if x['label']==name})==n for name,n in roots.items())
    target={67,69,71}
    assert not {x['m'] for x in refs}&target
    calls={name:sum(count for m,count in layer['top_missing'] if m in target)
           for name,layer in proof['layers'].items()}
    assert all(target<=set(dict(layer['top_missing'])) for layer in proof['layers'].values())
    return dict(manifest_ids=len(refs),unique_roots=roots,old_verified={k:assets[k] for k in
         ('git_blob_verified','decoded_pcm_matches','flac_entries','stream_ids','recorded_velocity_layers_per_slot',
         'independent_takes_per_slot','cache_paths')},missing_calls_67_69_71=calls,
         panel_R024={k:proof[k] for k in ('replayed','mapping_keys','contacts','layers')})


def main():
    assert __debug__
    result=dict(written=exposure())
    gc.collect()
    result['vocabulary'],refs=vocab()
    result['performance']=performances(refs)
    result['scores']=scores()
    result['instruments']=instruments()
    record=HERE/'sources.json'
    if record.is_file():
        expected=json.loads(record.read_bytes())
        changed=[n for n in expected.keys()|PINS.keys() if PINS.get(n)!=expected.get(n)]
        assert not changed,sorted(changed)
    table('coverage.json',result)
    table('sources.json',PINS)
    print('verified',len(PINS),'ledger inputs')


if __name__=='__main__':
    main()
