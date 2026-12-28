"""Compare native pedal panels using mapped, dry key power. No new readings.

.venv/bin/python -IB dev/practice/balance_compare.py TRIAL_SESSION_PREFIX
.venv/bin/python -IB dev/practice/balance_compare.py --self-check

All durations and intervals in the report use seconds. Ranges are half-open.
The installed stereo attacks are the sole signal source. No room, release
samples, decay after key-up or octave coupler. Organ is a schedule control.
"""
import argparse
from bisect import bisect_right
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import handoff_acoustics as keys  # also sets one-thread numerical limits
import numpy as np

ROOT = HERE.parents[1]
BASE = ROOT / 'local/instrument_practice/balance'
REFERENCE = '6a1dc5aeab3fdc176fbac9673685d80bea6fc95af83bf59bf767c367cf2e7a91'
ROLES = ('root','third','fifth')
MARGINS = (9,12,15)
GATE = -55.
HOP = .025
WIDTH = .1
PROTECTED = {'bare','zero','light','organ'}


def panel(prefix):
    if not re.fullmatch(r'[0-9a-f]{12,64}',prefix):
        raise ValueError('Use a session prefix of at least 12 hexadecimal digits')
    f = BASE / 'panel' / (prefix[:12]+'.json')
    data = json.loads(f.read_bytes())
    rows = {r['name']:r for r in data.pop('rows')}
    assert len(rows) == 80 and data['session'].startswith(prefix)
    assert {r['seed'] for r in rows.values()} == set(range(73700,73740))
    for row in rows.values():
        if 'error' in row:
            raise ValueError(f"{row['name']} was not issued: {row['error']}")
        assert row['issued'] == len(row['contacts'])
        notes = [[n['m'],n['on'],n['off'],n['tag']] for n in row['contacts']]
        digest = sha256(json.dumps(notes,separators=(',',':')).encode()).hexdigest()
        assert digest == row['wireSHA256']
        assert row['begin'] == row['bass'][row['first']]
        assert row['end'] == row['bass'][row['stop']]
    return dict(data, panelSHA256=keys.digest(f)), rows


def mapped():
    """Round 116 direct attack convention at mapped rate and gain, via libsndfile."""
    assert keys.digest(keys.SITE/'instrument.json') == keys.REF['site']
    # sources verifies each installed MP3's digest against the pinned bank.
    sources, decoder = keys.sources()
    env = {}
    for m in keys.KEYS:
        ref = keys.REF['keys'][str(m)]
        duration = (len(sources[ref['sample']])-1)/(44100*ref['rate'])
        centers = np.arange(WIDTH/2,duration,HOP)
        db = keys.level(sources,m,centers-WIDTH/2,WIDTH)
        assert abs(db.max()-ref['peak']) < .01
        assert round(duration*1000) == ref['ms']
        env[m] = (duration,10.**(db/10.))
    assert len(env) == 51 and len(sources) == 25
    return env, dict(decoder=decoder, mapping=keys.REF['site'], samples=keys.REF['samples'])


def levels(row, env):
    """Power-add simultaneous sounding keys by role across hands and octaves."""
    a, b = row['begin'], row['end']
    edges = np.r_[np.arange(a,b-1.e-10,HOP),b]
    assert np.all(np.diff(edges)>0)
    times = (edges[:-1]+edges[1:])/2
    power = np.zeros((3,len(times)))
    pc = {row['roles'][k]:i for i,k in enumerate(ROLES)}
    assert len(pc) == 3
    for n in row['contacts']:
        if n['on'] >= b or n['off'] <= a:
            continue
        m = n['m']
        if m%12 not in pc:
            continue
        duration, curve = env[m]
        age = times - n['on']
        down = (age>=0) & (times<n['off']) & (age<duration)
        j = np.rint((age[down]-WIDTH/2)/HOP).astype(int).clip(0,len(curve)-1)
        power[pc[m%12],down] += curve[j]
    return edges, 10*np.log10(np.maximum(power,1.e-16))


def masks(db, margin):
    result = {}
    for i,name in enumerate(ROLES):
        weaker = np.minimum(db[(i+1)%3],db[(i+2)%3])
        result[name+'Weak'] = (weaker>GATE) & (db[i]<weaker-margin)
    result['fifthOverRoot'] = (db[2]>GATE) & (db[2]>db[0]+margin)
    peak = db.max(axis=0)
    result['clear'] = (peak>GATE) & (db.min(axis=0)>=peak-margin)
    return result


def gates(db):
    """Which comparisons have sounding reference keys on this frame?"""
    out = {name+'Weak':np.minimum(db[(i+1)%3],db[(i+2)%3]) > GATE
           for i,name in enumerate(ROLES)}
    out['fifthOverRoot'] = db[2] > GATE
    out['clear'] = db.max(axis=0) > GATE
    return out


def spans(edges, mask):
    changed = np.flatnonzero(np.diff(np.r_[False,mask,False]))
    return [[round(float(edges[i]),6),round(float(edges[j]),6)]
            for i,j in changed.reshape((-1,2))]


def timings(old, new, env):
    edges, before = levels(old,env)
    other, after = levels(new,env)
    assert np.array_equal(edges,other)
    length = np.diff(edges)
    gates_a, gates_b = gates(before),gates(after)
    detail = {}
    for margin in MARGINS:
        a,b = masks(before,margin),masks(after,margin)
        cells = detail[margin] = {}
        for key, mask in a.items():
            yes,no = (b[key],mask) if key == 'clear' else (mask,b[key])
            gain,loss = yes & ~no, no & ~yes
            def total(where):
                return round(float(length[where].sum()),6)
            # A brief release can make an unchanged neighbour appear better
            # merely because one of its reference keys drops below the gate.
            def change(where):
                return dict(before=total(mask & where),after=total(b[key] & where),
                            gain=total(gain & where),loss=total(loss & where),
                            net=round(total(gain & where)-total(loss & where),6))
            row = change(True)
            joint = gates_a[key] & gates_b[key]
            row['jointGate'] = dict(change(joint),seconds=total(joint))
            if gain.any() or loss.any():
                row.update(gainAt=spans(edges,gain),lossAt=spans(edges,loss))
            cells[key] = row
    return detail


def entry(n):
    return n['tick'], n['m'], n['hand']


def surrounding(row, event):
    """This panel's adjoining tonic and subdominant are both plain 5/3s."""
    token = row['cfg']['text'].replace('|',' ').split()[event].partition('*')[0]
    if event+1>=len(row['bass']) or token.partition(':')[2] not in ('','53'):
        return None
    root = row['score'][event][0]%12
    quality = 3 if row['cfg']['key'].endswith('m') else 4
    tonic = row['score'][0][0]%12
    if root not in (tonic,(tonic+5)%12):
        return None
    return dict(begin=row['bass'][event],end=row['bass'][event+1],
                roles=dict(root=root,third=(root+quality)%12,fifth=(root+7)%12))


def paired(a, event, local, prior, n, previous, current):
    """Two aligned upper attacks support one returning key across the lift."""
    if not local or event+1 >= len(a['bass']):
        return None
    origin = a['bass'][event]
    width = round(a['score'][event][2]*960)
    step = (a['bass'][event+1]-origin)/width
    tick = n['tick'] - round(.054/step)
    up = tick + max(1,round(.003/step))
    at = origin+(tick-round(960*a['score'][event][1]))*step
    reset = n['on']-prior['off']
    if (not .049<=reset<=.056 or prior['end']!=up or not prior['on']<at<prior['off']
            or not .25-1e-8<=at-origin or not 0<n['on']-at<=.056
            or abs(n['on']-at-(n['tick']-tick)*step)>1e-8
            or abs(prior['off']-at-(up-tick)*step)>1e-8):
        return None
    pair = [r for r in previous.values() if r['hand']=='R' and r['tick']==tick]
    if (len(pair)!=2 or {n['m']%12, *(r['m']%12 for r in pair)}!=set(local['roles'].values())
            or any(abs(r['on']-at)>1e-8 or current.get(entry(r))!=r
                   or r['off']<=n['on'] or r['end']<=n['tick'] for r in pair)):
        return None
    return dict(partners=sorted(r['m'] for r in pair), partnerTick=tick, partnerOn=at,
                releaseLag=prior['off']-at, strikeLag=n['on']-at, reset=reset)


def violations(a,b):
    """Undo only splits on the same RH key. Refuse changes elsewhere."""
    errors, splits = [], []
    for key in ('seed','played','bass','score','length','begin','end'):
        if a[key] != b[key]:
            errors.append('different '+key)
    def lh(r):
        return [n for n in r['contacts'] if n['hand']=='L']
    if lh(a) != lh(b):
        errors.append('different left hand')
    for row in (a,b):
        if row['seed'] != row['played']:
            errors.append('seed retry')
        cfg = row['cfg']
        if a['group'] == 'bare':
            audible = [n for n in row['contacts']
                       if n['on']<row['end']-.01 and n['off']>row['begin']+.01]
            if (cfg['hands'] != [[0,0,1,'bare']] or len(audible)!=1 or
                    audible[0]['hand']!='L' or audible[0]['m']!=row['score'][0][0]):
                errors.append('bare mask violated')
        if a['group']=='light' and cfg.get('light')!=list(range(row['first'],row['stop'])):
            errors.append('wrong light mask')
        if a['group']=='zero' and cfg['florid']!=0:
            errors.append('wrong amount')
        if (a['group']=='organ') != (cfg['instrument']=='organ'):
            errors.append('wrong instrument')
    if a['group'] in PROTECTED and any(a[k]!=b[k] for k in
              ('contacts','sha256','wireSHA256','verified','transfers','figures')):
        errors.append('negative control changed')
    previous, current = [{entry(n):n for n in row['contacts']} for row in (a,b)]
    if len(previous)!=a['issued'] or len(current)!=b['issued']:
        errors.append('duplicate contact')
    if not previous.keys() <= current.keys():
        errors.append('lost original contact')
    added = defaultdict(list)
    for k in sorted(current.keys()-previous.keys()):
        n = current[k]
        parents = [r for r in previous.values() if r['m']==n['m'] and r['hand']=='R'
                   and r['tick']<n['tick']<r['end'] and r['on']<n['on']<r['off']]
        if n['hand']!='R' or len(parents)!=1:
            errors.append(['no unique old right key',k])
            continue
        added[entry(parents[0])].append(n)
    boundaries = a['bass'][a['first']+1:a['stop']]
    exception = set()
    for k,old in previous.items():
        if k not in current:
            continue
        first = current[k]
        if not added[k]:
            if first != old:
                errors.append(['unrelated change',k])
            continue
        chain = [first]+added[k]
        if first != dict(old, end=first['end'], off=first['off']):
            errors.append(['initial attack changed',k])
        if (chain[-1]['end'],chain[-1]['off']) != (old['end'],old['off']):
            errors.append(['final release changed',k])
        for prior,n in zip(chain,chain[1:]):
            key = entry(n)
            event = bisect_right(a['bass'],n['on'])-1
            place = 'principal' if a['first']<=event<a['stop'] else (
                'entry' if event<a['first'] else 'exit')
            local = a if place=='principal' else surrounding(a,event)
            if (not local or n['m']%12 not in local['roles'].values() or n['tag']!=old['tag']
                    or n['track']!=old['track'] or not local['begin']<=prior['off']<n['on']<local['end']
                    or not prior['tick']<prior['end']<n['tick']<n['end']
                    or not prior['on']<prior['off']<n['off']):
                errors.append(['invalid split',key])
            existing = any(r['hand']=='R' and r['tick']==n['tick'] and r['on']==n['on']
                           for r in previous.values())
            kind = 'group' if existing else None
            details = {}
            if not existing and b.get('pairedTrial'):
                proof = paired(a,event,local,prior,n,previous,current)
                if proof:
                    kind,details = 'pair',proof
            if not kind and n['m']%12==a['roles']['third']:
                for edge in boundaries:
                    if not old['on']<edge<=prior['off'] or edge in exception:
                        continue
                    matches = [r for r in previous.values() if r['hand']=='R'
                               and r['m']%12==a['roles']['fifth'] and edge<=r['on']<=edge+.14
                               and 0<=n['on']-r['on']<=.056 and r['off']>n['on']]
                    if len(matches)==1:
                        exception.add(edge)
                        kind = 'handoff'
                        break
            if not kind:
                errors.append(['new attack group',key])
            splits.append(dict(m=n['m'],tick=n['tick'],release=prior['off'],event=event,place=place,
                               attack=n['on'],end=n['off'],kind=kind,**details))
    return errors,splits


def summarize(rows):
    measured = [r for r in rows if 'timings' in r]
    report = dict(cases=len(rows),measured=len(measured),changed=sum(r['changed'] for r in rows),
                  gainContacts=sum(len(r['splits']) for r in rows),
                  locations=dict(Counter(s['place'] for r in rows for s in r['splits'])),
                  seconds=round(sum(r['end']-r['begin'] for r in measured),6))
    if not measured:
        return report
    out = report['margins'] = {}
    for margin in MARGINS:
        metrics = out[margin] = {}
        for key in measured[0]['timings'][margin]:
            cells = [r['timings'][margin][key] for r in measured]
            def totals(seq):
                values = {k:round(sum(x[k] for x in seq),6)
                          for k in ('before','after','gain','loss','net')}
                return dict(values, better=sum(x['net']>0 for x in seq),
                            worse=sum(x['net']<0 for x in seq),
                            tied=sum(x['net']==0 for x in seq),
                            changed=sum(x['gain']+x['loss']>0 for x in seq))
            joint = [x['jointGate'] for x in cells]
            metrics[key] = dict(totals(cells),jointGate=dict(totals(joint),
                                seconds=round(sum(x['seconds'] for x in joint),6)))
    return report


def compare(prefix,write):
    base,a = panel(REFERENCE)
    trial,b = panel(prefix)
    assert base['checkpoint']==trial['checkpoint'] and a.keys()==b.keys()
    assert all(trial['flags'][k]==v for k,v in base['flags'].items())
    env, bank = mapped()
    rows, outside = [], []
    errors = {}
    for name, old in a.items():
        new = b[name]
        assert all(old[k]==new[k] for k in
                   ('name','cfg','group','roles','seed','first','stop'))
        issues,splits = violations(old,dict(new,pairedTrial=trial['flags'].get('PAIRED')=='1'))
        row = dict(name=name,group=old['group'],instrument=old['cfg']['instrument'],
                   amount=old['cfg']['florid'],roles=old['roles'],begin=old['begin'],end=old['end'],
                   before=old['wireSHA256'],after=new['wireSHA256'],
                   changed=old['wireSHA256']!=new['wireSHA256'],splits=splits)
        rows.append(row)
        if issues:
            errors[name] = issues
            continue
        if row['instrument'] == 'harpsichord':
            row['timings'] = timings(old,new,env)
        for event in sorted({s['event'] for s in splits if s['place']!='principal'}):
            local = surrounding(old,event)
            excerpt = dict(row, **local, splits=[s for s in splits if s['event']==event])
            excerpt['timings'] = timings(dict(old,**local),dict(new,**local),env)
            outside.append(excerpt)
    buckets = defaultdict(list)
    for row in rows:
        buckets[row['group']].append(row)
        if row['group'] in ('isolated','repeated'):
            buckets['tonic'].append(row)
            buckets['amount-'+str(row['amount'])].append(row)
        if any(s['place']=='principal' for s in row['splits']):
            buckets['principal-changed'].append(row)
    report = dict(base=base,trial=trial,samples=bank,
        method=dict(gateDBFS=GATE,marginsDB=MARGINS,hop=HOP,window=WIDTH,
                    envelope='key-down stereo sample power at nearest mapped age, summed by role',
                    weak='both others above gate and weaker of those two exceeds role by margin',
                    fifthOverRoot='fifth above gate and exceeds summed root by margin',
                    clear='strongest above gate and all three within margin of strongest',
                    gain='seconds removing a weak or excess frame, or adding a clear frame',
                    loss='seconds adding a weak or excess frame, or removing a clear frame',
                    net='gain minus loss, positive means improvement',
                    jointGate='same test restricted to frames satisfying the reference gate on both arms',
                    clocks='issued note ticks and seconds, bass times and total length only',
                    controls='organ checked for schedule invariance only',
                    intervals='changes in seconds from start of reading, end exclusive'),
        errors=errors,all=summarize(rows),
        groups={key:summarize(v) for key,v in buckets.items()},
        surrounding=summarize(outside),rows=rows,outside=outside)
    assert all(r['changed']==bool(r['splits']) for r in rows if r['name'] not in errors)
    if write:
        dest = BASE/'compare'
        dest.mkdir(parents=True,exist_ok=True)
        f = dest/(trial['session'][:12]+'.json')
        f.write_text(json.dumps(report,allow_nan=False)+'\n')
        print(f)
    for which, group in [('principal',report['all']),('surrounding',report['surrounding'])]:
        print(which, {k:v for k,v in group.items() if k!='margins'})
        if group['measured']:
            for key,stat in group['margins'][12].items():
                print(key,stat)
    if errors:
        raise AssertionError(errors)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Run with assertions enabled')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('prefix',nargs='?')
    parser.add_argument('--self-check',action='store_true')
    options = parser.parse_args()
    if bool(options.prefix)==options.self_check:
        parser.error('Select a trial session or --self-check')
    compare(options.prefix or REFERENCE,not options.self_check)
