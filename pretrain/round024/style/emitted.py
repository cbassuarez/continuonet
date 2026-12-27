"""Pulse, ornament and hand differences in verified events of a single R024 graph."""
from collections import Counter
from contextlib import nullcontext
import gc
from hashlib import sha256
from itertools import combinations
import json
import os
from pathlib import Path
import resource
from statistics import mean
import sys
from unittest.mock import patch

for setting in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','VECLIB_MAXIMUM_THREADS'):
    os.environ[setting]='1'

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
OUTPUT=ROOT/'local/round024/style'
PLAYER=ROOT/'local/round024/player-1aad0e02855e'
PIN='1aad0e02855e4326d4b712bb9f53666cf43f6bb239516e235f7cf9f5cc425627'
MATERIAL = {
    'C':dict(key='C',finish='C3*3',text='C3*1 E3*1 A2*1 | F2*1 D3*1 G2*1 | A2*1 C3*1 F2*1 | D3*1 F2*1 G2*1'),
    'Dm':dict(key='Dm',finish='D3*3',text='D3*1 F3*1 Bb2*1 | G2*1 E3:6*1 A2:#*1 | Bb2*1 D3*1 G2*1 | E3:6*1 G2*1 A2:#*1'),
    'F':dict(key='F',finish='F2*3',text='F2*3 | D3*3 | Bb2*3 | C3*3')
}
LABELS=('unspecified','passacaille','chaconne','sicilienne')
SEEDS=range(241401,241409)
CLOCK=750000


def digest(x):
    return sha256(json.dumps(x,sort_keys=True,allow_nan=False,default=lambda v:v.item()).encode()).hexdigest()


def load():
    os.chdir(PLAYER)
    sys.path.insert(0,str(PLAYER))
    global reader,play,priority
    manifest=json.loads((PLAYER/'r024/manifest.json').read_bytes())
    assert manifest['sha256']==PIN and digest(manifest['files'])==PIN
    for path,expected in manifest['files'].items():
        assert sha256((PLAYER/path).read_bytes()).hexdigest()==expected
    import reader,play,priority
    assert Path(reader.__file__).parent==PLAYER and reader.round024 is reader.chains
    OUTPUT.mkdir(exist_ok=True,parents=True)


def trim():
    for module in list(sys.modules.values()):
        if not str(getattr(module,'__file__','')).startswith(str(PLAYER)):
            continue
        for obj in tuple(vars(module).values()):
            if hasattr(obj,'cache_clear') and hasattr(obj,'cache_info') and obj.cache_info().currsize>=3:
                obj.cache_clear()
    gc.collect()
    peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/(1048576 if sys.platform=='darwin' else 1024)
    assert peak < 142,peak
    return round(peak,2)


def fixed_clock(events):
    original=play.perform
    def perform(*args,**kw):
        return original(*args,**dict(kw,clock33=[CLOCK]*events))
    return patch.object(play,'perform',perform)


def instruction(source,signature,seed,label):
    cfg=dict(**MATERIAL[source],passes=2,meter=signature,bpm=80,timing='micro',seed=seed,
             instrument='harpsichord',school='continuo',florid=1)
    if type(label) is int:
        cfg['rh_options']=dict(omit=[i for i in range(25) if i==24 or i%3!=label-1])
    else:
        cfg['style']=label
    return cfg


def measure(cfg,controlled):
    trim()
    count=2*cfg['text'].count('*')+1
    with fixed_clock(count) if controlled else nullcontext():
        p=reader.round024(**cfg)
    raw=reader.verified24(p)
    q=reader.performance(p)
    assert q['midi']==sha256(raw).hexdigest()
    assert q['ppq']==960 and len(q['events'])==count and len(q['slots'])==count
    assert q['events'][0]['meter']['meter']==cfg['meter']
    assert p['mr06']['style']==priority.dance(cfg.get('style','unspecified'))
    assert p['round024']['omit']==cfg.get('rh_options',{}).get('omit',[])
    assert not p['counterpoint']['unprepared'] and not p['counterpoint']['parallels']
    if controlled:
        assert q['tempo'] and all(v==CLOCK for t,v in q['tempo'])
    sig = cfg['meter']
    unit = 960 if sig=='3/4' else 1440
    attacks = sorted(q['contacts'],key=lambda r:(r['start'],r['pitch'],r['track']))
    right = [x for x in attacks if x['track']==2]
    ornament = [x for x in right if 'ornament' in x['line']['roles']]
    end = (count-1)//2
    def notes(items):
        return [(c['start'],c['stop'],c['pitch'],c['track']) for c in items]
    def pulse(items):
        bins=[0]*(2880//unit)
        for c in items:
            if c['event']!=count-1:
                bins[(c['start']%2880)//unit]+=1
        return bins
    def registers(hand):
        groups = []
        for i in range(8):
            keys = [x['pitch'] for x in attacks if x['hand']==hand and x['start']//2880==i]
            groups.append([min(keys),max(keys)] if keys else None)
        return groups
    def phases(start):
        return Counter((c['start']-start*11520,c['pitch']) for c in right if start*end<=c['event']<(start+1)*end)
    a,b=phases(0),phases(1)
    recurrence=dict(same=sum((a&b).values()),added=sum((b-a).values()),lost=sum((a-b).values()),
                    attacks=[sum(a.values()),sum(b.values())],
                    ornaments=[sum(i*end<=x['event']<(i+1)*end for x in ornament) for i in range(2)])
    windows = [c for c in right if q['events'][c['event']]['meter']['phase'] in ('approach','arrival')]
    proposals=[(line['slot'],r['head'],r['tilt']) for line in p['voicelines'] for r in line.get('priority05',[])]
    features=dict(
        notes=notes(attacks),clock=q['tempo'],pitches=[n['pitch'] for n in right],
        upper=[(n['start'],n['pitch']) for n in right],right_lifts=[(n['stop'],n['pitch']) for n in right],
        bass=notes(x for x in attacks if x['track']==0),
        left_support=notes(x for x in attacks if x['track']==1),
        score=[(s['start'],s['stop'],s['bass'],s['figure']) for s in q['slots']],
        pulse=pulse(right),displacement=[n['start']%unit for n in right],
        grips=[s['voicing'] for s in q['slots']], ornament=notes(ornament),
        vocabulary=Counter(n['kind'] for n in ornament), placement=pulse(ornament),
        recurrence=recurrence,range_right=registers('R'),range_left=registers('L'),
        cadence_plan=[(c['arrival'],c['kind'],c['level'],c['third']) for c in p['cadential']['cadences']],
        cadence_sound=notes(windows),registration=q['registration'],priority=proposals,
        fingers=p['fingering']['assignments'])
    inspect=('pulse','placement','vocabulary','recurrence','range_right','range_left','cadence_plan')
    return dict(sha256=q['midi'],style=p['mr06']['style'],proposals=len(proposals),upper_count=len(right),
                ornaments=len(ornament),hashes={k:digest(v) for k,v in features.items()},
                details={k:features[k] for k in inspect}),raw


def run(source,meter,seed,controlled,manual=False):
    labels=(1,2,3) if manual else LABELS
    case=dict(source=source,meter=meter,seed=seed,manual=manual,controlled=controlled,readings={})
    raw={}
    for label in labels:
        cfg=instruction(source,meter,seed,label)
        try:
            info,raw[label]=measure(cfg,controlled)
            case['readings'][label]=info
        except reader.NoReading as exc:
            case['readings'][label]=dict(refused=str(exc)[-600:])
    result=case['readings']
    valid=[k for k,v in result.items() if 'hashes' in v]
    if len(valid)!=len(labels):
        return case,raw
    covered=labels if manual else labels[1:]
    def distinct(k,names=covered):
        return len({result[name]['hashes'][k] for name in names})
    assert distinct('score',labels)==1
    if controlled:
        assert distinct('clock',labels)==1
    if not manual:
        assert result['unspecified']==result['passacaille']
    case['unique']={k:distinct(k) for k in result[labels[0]]['hashes']}
    case['pairs']={str(a)+'-'+str(b):distinct('notes',(a,b))==2 for a,b in combinations(covered,2)}
    case['ready']=(distinct('upper')==3 and distinct('clock')==1 and distinct('bass')==1)
    return case,raw


def summary(cases):
    good=[c for c in cases if 'unique' in c]
    failures=[dict(seed=c['seed'],labels=[str(k) for k,v in c['readings'].items() if 'refused' in v]) for c in cases if 'unique' not in c]
    if not good:
        return dict(attempts=len(cases),failures=failures)
    k=good[0]
    title_observations=3*len(good)
    return dict(attempts=len(cases),failures=failures,complete=len(good),
        changed={f:sum(c['unique'][f]>1 for c in good) for f in k['unique']},
        pairs={f:sum(c['pairs'][f] for c in good) for f in k['pairs']},
        unique_notes=Counter(c['unique']['notes'] for c in good),
        notes_ceiling=sum(c['unique']['notes'] for c in good)/title_observations,
        ready=[c['seed'] for c in good if c['ready']],
        means={label:{f:mean(c['readings'][label][f] for c in good) for f in ('upper_count','ornaments','proposals')}
               for label in k['readings']})


def main():
    if not __debug__:
        raise SystemExit('Enable assertions')
    load()
    aliases={k:priority.dance(k) for k in (*LABELS,'passacaglia','siciliana','ciaccona','chacone')}
    info=dict(player=PIN,aliases=aliases,exercises=MATERIAL,groups={},examples={})
    groups=info['groups']
    with (OUTPUT/'readings.jsonl').open('w') as f:
        for controlled in (True,False):
            mode='fixed' if controlled else 'natural'
            tasks=[(s,m,False) for s in MATERIAL for m in ('3/4','6/8')]+[('C','3/4',True)]
            for source,meter,manual in tasks:
                name=mode+' '+source+' '+meter+(' manual' if manual else '')
                rows=[]
                for seed in SEEDS:
                    case,midi=run(source,meter,seed,controlled,manual)
                    rows.append(case)
                    f.write(json.dumps(case,allow_nan=False)+'\n')
                    group=mode+(' manual' if manual else ' labels')
                    if 'unique' in case and case['unique']['upper']==3 and group not in info['examples']:
                        if controlled and not case['ready']:
                            continue
                        example=dict(source=source,meter=meter,seed=seed,controlled=controlled,
                                     ready=case['ready'],readings={})
                        for label,v in case['readings'].items():
                            part={k:v[k] for k in ('style','sha256','upper_count','ornaments','details')}
                            part['config']=instruction(source,meter,seed,label)
                            example['readings'][label]=part
                            if manual and controlled:
                                (OUTPUT/('pulse'+str(label)+'.mid')).write_bytes(midi[label])
                        info['examples'][group]=example
                block=summary(rows)
                groups[name]=block
                f.flush()
                print(name,block.get('complete'),block.get('unique_notes'),block.get('ready'),trim(),flush=True)
    (HERE/'emitted.json').write_text(json.dumps(info,indent=2,allow_nan=False)+'\n')


if __name__=='__main__':
    main()
