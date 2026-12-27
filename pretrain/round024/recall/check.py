"""One-process contact-memory census against the frozen R023 graph."""
from collections import Counter, defaultdict
from contextlib import contextmanager, nullcontext
from copy import deepcopy
import gc
from hashlib import sha256
import json
import os
from pathlib import Path
import resource
import sys
from unittest.mock import patch

for key in ('VECLIB_MAXIMUM_THREADS','OPENBLAS_NUM_THREADS','OMP_NUM_THREADS'):
    os.environ[key] = '1'
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PLAYER = ROOT/'local/round023/player-50e43788b5e3'
OUT = ROOT/'local/round024/recall'
BASE = dict(text='C3*2 A2*2 | F2*2 D3*2 | G2*2 E3*2 | A2*2 F3*2',key='C',meter=4,
            passes=3,bpm=84,finish='C3*4',timing='micro')
MINOR = dict(BASE,text='G2*2 A2*2 | Bb2*2 G2*2 | C3*2 D3:#*2 | G2*2 F2*2',
             key='Gm',finish='G2*4',florid=.5)
GROUND = dict(BASE,text='F2*3 | A2*3 | C3*3 | D3*3',key='F',passes=5,meter=3,
              finish='F2*3',florid=0)


def load():
    global reader, play, voice14, grips04, recall24, keyaudit, substitution15, figcheck, ear20
    os.chdir(PLAYER)
    manifest = json.loads((PLAYER/'r023/manifest.json').read_text())
    assert sha256(json.dumps(manifest['files'],sort_keys=True).encode()).hexdigest()==manifest['sha256']
    assert all(sha256((PLAYER/k).read_bytes()).hexdigest()==v for k,v in manifest['files'].items())
    sys.path[:0] = [str(PLAYER),str(HERE)]
    import reader, play, voice14, grips04, recall24, keyaudit, substitution15, figcheck, ear20
    assert Path(reader.__file__).parent==PLAYER and reader.round023 is reader.chains
    return manifest['sha256']


def release_tables():
    # Bounded test memory. Clear only pure package lookup caches between readings.
    for module in list(sys.modules.values()):
        if not str(getattr(module,'__file__','')).startswith(str(PLAYER)):
            continue
        for obj in tuple(vars(module).values()):
            if hasattr(obj,'cache_clear') and hasattr(obj,'cache_info') and obj.cache_info().currsize>=3:
                obj.cache_clear()
    gc.collect()
    mb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/(1048576 if sys.platform=='darwin' else 1024)
    if mb>142:
        raise MemoryError(f'Peak {mb:.1f} MiB')
    return round(mb,2)


@contextmanager
def hook():
    # The archived parent does not yet contain the one-line R024 hook.
    # Voice15 calls super().hear(i) at precisely this point.
    original = voice14.Player.hear
    def observe(player,i):
        recall24.observe(player,i)
        return original(player,i)
    with patch.object(voice14.Player,'hear',observe):
        yield


@contextmanager
def matched(base):
    # Same intervention as pretrain/round023/controlled.py, before commitment.
    perform, choose = play.perform, grips04.choose
    clock = [int(e['mpb']) for e in base['trajectory']]
    left = defaultdict(list)
    for n in base['actions']:
        if n['hand']=='L':
            left[n['i']].append((round(n['on']*960),round(n['end']*960),n['m'],'L',n['kind'],True))
    def fixed(*a,**kw):
        return perform(*a,**dict(kw,clock33=clock))
    def proposal(p,i,events,quiet):
        return [n for n in choose(p,i,events,quiet) if n[3]!='L'] + left[i]
    with patch.object(play,'perform',fixed),patch.object(grips04,'choose',proposal):
        yield


def play_one(cfg,**control):
    release_tables()
    with recall24.policy(**control):
        p = reader.round023(**cfg)
    midi = reader.verified23(p)
    rows = recall24.verify(p,midi)
    notes,tempo,q = keyaudit.decode(midi)
    assert q==960 and keyaudit.scan(notes,tempo,q)['passed']
    assert substitution15.verify(notes,tempo,q,p['fingering']['assignments'])
    assert not p['counterpoint']['unprepared'] and not p['counterpoint']['parallels']
    assert p['mr09']['policy']=='mr09' and p['mr06']['mode']=='free'
    events = [(m,a/q,(b-a)/q,int(h==0)) for a,b,m,h in notes]
    report = figcheck.check(p['expanded'],p['sig'],events,.01)
    assert not report['misses'] and report['bass']['pitches_and_onsets_match']
    return p,midi,rows,notes,tempo


def screen(p,midi,notes,tempo):
    summary = ear20.analyze(midi)['summary']
    measures = {key:summary[key] for key in ('five_isolated','floor_plateau','scalar_runs')}
    # Repeat the previous audit's executed voice and next-any-attack screens.
    ms = keyaudit.clock(tempo)
    span = lambda a,b: (ms(b)-ms(a))/960000
    after = sorted({a for a,b,m,h in notes if h==2})
    severe = quiet = 0
    for n in p['actions']:
        if n['hand']!='R':
            continue
        a,b = round(960*n['on']),round(960*n['end'])
        if round(span(a,b),2)>=60:
            continue
        nxt = next((x for x in after if x>a),None)
        quiet += int(nxt is not None and round(span(b,nxt),3)>100)
        lines = p['voicelines'][n['i']].get('voices',[])
        line = next((v for v in lines if any(t==a and k==n['m'] for k,t,_ in v)),[])
        same = next((x for _,x,_ in line if x>a),None)
        severe += int(same is not None and round(span(b,same))>100)
    return dict(measures,severe=severe,quiet_after60=quiet)


def fingers(p,cut):
    out = []
    for n in p['fingering']['assignments']:
        if n['tick']>=cut:
            continue
        row = dict(n,end=min(cut,n['end']))
        transfer = row.pop('transfer',None)
        if transfer and transfer['start']<cut:
            row['transfer'] = dict(transfer,end=min(cut,transfer['end']))
        out.append(row)
    return out


def compare(one,two,fixed):
    a,ma,(x,),an,at = one
    b,mb,(y,),bn,bt = two
    for field in ('past','event','lag','slot','voice','note','edge','start','original','x','draw'):
        assert x[field]==y[field],field
    j,m,edge = x['event'],x['note'],x['edge']
    past = x['past']
    cue, = [q for q in past if q[0]==j-x['lag']]
    assert x['visible']==past and y['visible']==[q for q in past if q!=cue]
    assert x['hold']!=y['hold'] and 'release' in x and 'release' in y, 'proposal declined'
    assert a['expanded']==b['expanded'] and a['bass']==b['bass'], 'different score'
    assert a['structure'][:x['slot']+2]==b['structure'][:x['slot']+2], 'destination moved'
    assert a['registration']==b['registration'], 'different registration'
    assert a['mr09']==b['mr09'], 'different MR09 result'
    stop = min(x['release'],y['release'])
    prefix = lambda ns: [(t,min(u,stop),k,h) for t,u,k,h in ns if t<stop]
    assert prefix(an)==prefix(bn), 'earlier strike or lift'
    fa,fb = fingers(a,stop),fingers(b,stop)
    assert fa==fb, 'earlier finger difference'
    assert [(t,v) for t,v in at if t<=stop]==[(t,v) for t,v in bt if t<=stop], 'earlier tempo'
    same_left = [n for n in an if n[3]!=2]==[n for n in bn if n[3]!=2]
    if fixed:
        assert at==bt and same_left, 'unmatched controls'
    brief,long = (bn,an) if x['hold'] else (an,bn)
    sustained, = [u for t,u,k,h in long if t==x['start'] and k==m and h==2]
    attack = next((t for t,u,k,h in brief if h==2 and k==m and edge<=t<sustained),None)
    assert attack is not None, 'no contrasting reattack before the sustained key lifted'
    changed = sorted(set((t,k) for t,u,k,h in an if h==2)^set((t,k) for t,u,k,h in bn if h==2))
    assert changed and changed[0][0]>=stop, 'different or absent earlier attack'
    def target(p):
        return [n for n in p['fingering']['assignments']
                if n['track']==2 and n['pitch']==m and n['tick'] in (x['start'],attack)]
    return dict(event=j, lag=x['lag'], prior=cue, note=m, voice=x['voice'],
        draw=x['draw'], probabilities=[x['probability'],y['probability']],full_holds=x['hold'],
        start=x['start'], lift=stop, edge=edge, reattack=attack, held_until=sustained,
        prior_fingers=len(fa), prior_contacts=len(prefix(an)), target_fingers=[target(a),target(b)],
        grip=a['structure'][x['slot']]['voicing'],
        next_grip=a['structure'][x['slot']+1]['voicing'],
        same_left=same_left, same_clock=at==bt, same_structure=a['structure']==b['structure'],
        first_clock_difference=next((t for t,u in at if (t,u) not in bt),None),
        first_attack_difference=changed[0], full=sha256(ma).hexdigest(),hidden=sha256(mb).hexdigest(),
        measurements=[screen(a,ma,an,at),screen(b,mb,bn,bt)])


def contrast(cfg,base,event,lag,fixed):
    with matched(base[0]) if fixed else nullcontext():
        if fixed:
            assert play_one(cfg)[1]==base[1], 'sham changed MIDI'
        pair = [play_one(cfg,event=event,lag=lag,hide=hide) for hide in (False,True)]
    return compare(*pair,fixed)


def controls():
    cases = [('one',dict(text='C3:53*4',key='C',seed=240901),None),
             ('missing',dict(MINOR,seed=240801),19),
             ('moving',dict(text='D3:53*3 | A2:54-5#3*3',key='Dm',passes=6,seed=240902),9)]
    for third in ('85n3','853'):
        cases.append((third,dict(text='C3*2 F2:6*2 | Ab2:763*2 G2:'+third+'*2',
                                 key='Cm',seed=71102,meter=4,bpm=76,timing='micro'),2))
    results = {}
    for name,cfg,target in cases:
        _,normal,_,_,_ = play_one(cfg)
        for hide in (False,True):
            _,other,rows,_,_ = play_one(cfg,event=target,lag=16 if name=='missing' else 8,hide=hide)
            assert not rows and normal==other, name
        results[name] = sha256(normal).hexdigest()
    for request in ({'event':False},{'event':2,'lag':2},{'lag':8.0}):
        try:
            with recall24.policy(**request):
                raise AssertionError('bad control accepted')
        except ValueError:
            pass
    # Repair or corrupt an earlier duration, leaving every trace field alone.
    import assess10
    p,raw,(row,),_,_ = play_one(dict(MINOR,seed=240854),event=19,lag=16)
    changed = deepcopy(p)
    note, = [n for n in changed['actions'] if n['m']==79 and n['event']==3 and n['hand']=='R']
    note['end'] = changed['bass'][4][1]+.3
    try:
        recall24.verify(p,assess10.encode(changed))
    except ValueError as exc:
        assert 'Earlier contact changed' in str(exc)
        results['corrupted_prior'] = 'rejected'
    else:
        raise AssertionError('stale contact accepted')
    return results


def main():
    if not __debug__:
        raise SystemExit('Enable assertions')
    pin = load()
    OUT.mkdir(parents=True,exist_ok=True)
    report = dict(package=pin,cases=[],totals={},pairs=[])
    limited = Counter()
    with hook():
        report['controls'] = controls()
        for label,exercise,seeds in [('C',BASE,range(240801,240817)),('Gm',MINOR,range(240801,240817)),
                                     ('F',GROUND,range(240801,240817)),('extra',MINOR,range(240817,240865))]:
            totals = Counter()
            for seed in seeds:
                cfg = dict(exercise,seed=seed)
                case = dict(panel=label,seed=seed)
                report['cases'].append(case)
                try:
                    base = play_one(cfg,trace=True)
                    case['midi'] = sha256(base[1]).hexdigest()
                    assert play_one(cfg)[1]==base[1], 'recording observations changed MIDI'
                except (reader.NoReading,ValueError,AssertionError) as exc:
                    case['decline'] = repr(exc)[-600:]
                    totals['declined'] += 1
                    continue
                totals['accepted'] += 1
                case['events'] = []
                for row in base[2]:
                    case['events'].append({k:row[k] for k in ('event','voice','note','probability','draw','alternatives')})
                    for d,prob in row['alternatives'].items():
                        totals['eligible'+d] += 1
                        if (row['draw']>1-prob)==row['hold']:
                            continue
                        totals['crossed'+d] += 1
                        if limited[d]>=12:
                            continue
                        limited[d] += 1
                        item = dict(panel=label,seed=seed,event=row['event'],lag=int(d))
                        for fixed,k in ((False,'natural'),(True,'matched')):
                            try:
                                item[k] = contrast(cfg,base,row['event'],int(d),fixed)
                            except (reader.NoReading,ValueError,AssertionError) as exc:
                                item[k] = dict(decline=repr(exc)[-600:])
                        report['pairs'].append(item)
                        print(label,seed,row['event'],d,[item[k].get('decline','verified') for k in ('natural','matched')],flush=True)
            report['totals'][label] = dict(totals)
            report['peak_mib'] = release_tables()
            (OUT/'results.json').write_text(json.dumps(report,indent=2)+'\n')
            print(label,dict(totals),report['peak_mib'],'MiB',flush=True)
    assert all('decline' not in c for c in report['cases'])
    for seed in (240805,240854):
        row, = [r for r in report['pairs'] if r['seed']==seed]
        assert all('reattack' in row[k] for k in ('natural','matched'))
    summary = {k:v for k,v in report.items() if k not in ('cases','peak_mib')}
    (HERE/'measurements.json').write_text(json.dumps(summary,indent=2)+'\n')


if __name__=='__main__':
    main()
