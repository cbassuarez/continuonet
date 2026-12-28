"""Native paired comparison of an opening tonic pedal with a final pivot.

With MIDDLE.md exports, BALANCE=1 and PAIRED=1, issue a reference.
Set CONTINUONET_ANCHOR_BASS=1 and issue again in a fresh process.
Use 'compare PREFIX' for dry installed-key comparisons against the reference.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / 'local/instrument_practice/balance/oriented/cases'
sys.path.insert(0,str(HERE))
from balance_returns import BASE, PIN, digest, store

REFERENCE = 'cb08837e124bfde714e2703d7422f4b8a7ac2d70b97af2791d88fa4a52b68624'
REQUIRED = dict(BASE, BALANCE=1, PAIRED=1)


def exercises():
    # Two distinct lengths and tempi per key. The only altered third
    # cancelling a signature flat in these cadences is B natural in C minor.
    families = (
        ('C',  0, 'C3', 'F3',  'G2:7',  (4,55), (6,83)),
        ('F',  5, 'F3', 'Bb2', 'C3:7',  (5,72), (4,49)),
        ('Bb',10, 'Bb2','Eb3', 'F3:7',  (6,54), (5,90)),
        ('D',  2, 'D3', 'G2',  'A2:7',  (4,65), (6,47)),
        ('G',  7, 'G2', 'C3',  'D3:7',  (5,46), (4,86)),
        ('Am', 9, 'A2', 'D3',  'E3:#3', (6,73), (5,50)),
        ('Cm', 0, 'C3', 'F3',  'G2:n3', (4,57), (5,78)),
        ('Dm', 2, 'D3', 'G2',  'A2:#3', (6,51), (4,81)),
        ('Em', 4, 'E3', 'A2',  'B2:#3', (5,67), (6,45)),
        ('Gm', 7, 'G2', 'C3',  'D3:#3', (4,89), (6,52)),
    )
    for i,(key,root,I,IV,V,*variants) in enumerate(families):
        roles = dict(root=root,third=(root+(3 if key.endswith('m') else 4))%12,
                     fifth=(root+7)%12)
        for j,(n,bpm) in enumerate(variants):
            seed = 73810+i+10*j
            for group,level in [('off',0),('active',25),('active',50),('active',75),
                                ('active',100),('sixth',100),('light',100)]:
                notes = [I]*n+[IV,V,I]
                if group=='sixth':
                    notes[n//2] += ':6'
                cfg = dict(text=' | '.join(x+'*4' for x in notes),meter='4/4',key=key,
                           style='air',instrument='harpsichord',timing='micro',bpm=bpm,
                           tries=1,passes=1,seed=seed,silent=[],school='diruta',
                           closing='key',florid=level/100)
                if group=='light':
                    cfg['light']=[n//2]
                yield dict(name=f'{seed}-{group}-{level}',group=group,level=level,
                           cfg=cfg,roles=roles,stop=n)


def capture(api, test):
    import figures
    from passage_audit import capture as issued
    cfg, n = test['cfg'], test['stop']
    written = figures.read(cfg['text'],cfg['key'],4.)
    slots = written['slots']
    pcs = set(test['roles'].values())
    root = test['roles']['root']
    assert len(slots)==n+3 and len({s.b for s in slots[:n]})==1
    assert [s.b%12 for s in slots]==[root]*n+[(root+5)%12,(root+7)%12,root]
    assert (root-1)%12 in slots[-2].pcs and set(slots[-1].pcs)==pcs
    for j,s in enumerate(slots[:n]):
        if test['group']=='sixth' and j==n//2:
            assert s.text=='6' and set(s.pcs)!=pcs
        else:
            assert s.text=='_' and set(s.pcs)==pcs
    reader, realize = api['reader'],api['realize']
    chains = reader.chains
    plans, wire = [], {}
    def observe(**kw):
        plan = chains(**kw)
        plans.append(plan)
        return plan
    def issue(payload):
        response = realize(payload)
        wire.update(json.loads(response))
        return response
    with patch.object(reader,'chains',observe):
        result = issued(dict(api,realize=issue),cfg)
    assert result['played']==cfg['seed'] and result['score']==written['events']
    for note, (m,on,off,tag) in zip(result['contacts'],wire['notes'],strict=True):
        assert (note['m'],note['on'],note['off'])==(m,on,off)
        note['tag']=tag
    plan = plans[-1]
    grips = [list(s['voicing']) for s in plan['structure']]
    assert len(grips)==n+3
    return dict(test,**result,begin=result['bass'][0],end=result['bass'][n],
                pivot=result['bass'][n-1],length=wire['length'],grips=grips,
                fingers=plan['fingering']['assignments'],wireSHA256=digest(wire['notes']),
                tempo=[t['mpb'] for t in plan['trajectory']])


def issue(prefix):
    import preview, form_test
    flags = {k.removeprefix('CONTINUONET_'):v for k,v in os.environ.items()
             if k.startswith('CONTINUONET_') and v.isdigit()}
    assert all(flags.get(k)==str(v) for k,v in REQUIRED.items())
    tests = list(exercises())
    assert len(tests)==len({t['name'] for t in tests})==140
    assert {t['cfg']['seed'] for t in tests}==set(range(73810,73830))
    files, meta = preview.snapshot()
    session = meta['session']
    assert meta['checkpoint']==PIN
    assert not prefix or session.startswith(prefix), session
    assert (session!=REFERENCE)==(flags.get('ANCHOR_BASS')=='1'),session
    with patch.object(preview,'snapshot',return_value=(files,meta)):
        api = form_test.bridge()
    print('Session',session,'test digest',digest(tests),flush=True)
    rows = []
    for i,t in enumerate(tests,1):
        try:
            rows.append(capture(api,t))
        except ValueError as exc:
            rows.append(dict(t,error=str(exc)))
        if i%35==0:
            print(i,'issued or declined',flush=True)
    OUT.mkdir(parents=True,exist_ok=True)
    output = OUT / (session[:12]+'.json')
    panel = dict(session=session,checkpoint=PIN,flags=flags,inputs=digest(tests),
                 resources=digest({k:sha256(v).hexdigest() for k,v in files.items()
                                   if k!='checkpoint.json'}),rows=rows)
    if output.exists():
        assert digest(json.loads(output.read_bytes()))==digest(panel)
    else:
        store(output,panel)
    print('Declined',[(r['name'],r['error']) for r in rows if 'error' in r])
    print('Saved',output)


def load(prefix):
    if not re.fullmatch('[a-f0-9]{12,64}',prefix or ''):
        raise ValueError('Supply at least 12 hexadecimal session characters')
    f = OUT/(prefix[:12]+'.json')
    panel = json.loads(f.read_bytes())
    assert panel['session'].startswith(prefix) and panel['checkpoint']==PIN
    tests = list(exercises())
    assert digest(tests)==panel['inputs']
    rows = panel.pop('rows')
    for t,r in zip(tests,rows,strict=True):
        assert {k:r[k] for k in t}==t
        if 'error' not in r:
            assert r['verified']==len(r['fingers'])==len(r['contacts'])
            assert digest([[c['m'],c['on'],c['off'],c['tag']] for c in r['contacts']])==r['wireSHA256']
    return dict(panel,fileSHA256=sha256(f.read_bytes()).hexdigest()),rows


def hand(r):
    n = r['stop']
    lo,hi = [round(960*r['score'][i][1]) for i in (n-1,n)]
    # A fixed pulse boundary is observable even if the gesture begins early.
    # Carried notes are compared in full, including their original attacks.
    fingers = r['fingers']
    contacts = r['contacts']
    right = [c for c in contacts if c['hand']=='R' and c['tick']<hi]
    hold = [c for c in right if c['tick']<lo]
    pivot = [c for c in right if c['tick']>=lo]
    fixed = dict(seed=r['played'],score=r['score'],tempo=r['tempo'],bass=r['bass'],
                 length=r['length'],lastAndLaterGrip=r['grips'][n-1:],
                 leftContacts=[c for c in contacts if c['hand']=='L'],
                 leftFingers=[f for f in fingers if f['hand']=='L'],
                 laterContacts=[c for c in contacts if c['tick']>=hi],
                 laterFingers=[f for f in fingers if f['tick']>=hi],
                 carriedContacts=[c for c in contacts if c['tick']<hi<c['end']],
                 carriedFingers=[f for f in fingers if f['tick']<hi<f['end']])
    def pitches(notes):
        return dict(sorted(Counter(c['m'] for c in notes).items()))
    stats = dict(grip=r['grips'][0],pivotGrip=r['grips'][n-1],
                 attacks=len(hold),pitches=pitches(hold),pivotAttacks=len(pivot),
                 pivotPitches=pitches(pivot),carried=len(fixed['carriedFingers']),
                 pivotFingers=digest([f for f in fingers if f['hand']=='R' and lo<=f['tick']<hi]),
                 later=len(fixed['laterFingers']),left=len(fixed['leftFingers']),
                 pcs=sorted({c['m']%12 for c in right}),
                 outside=[(c['tick'],c['m']) for c in right
                          if c['m'] not in r['grips'][c['tick']//3840]])
    return fixed,stats


def compare(prefix):
    import balance_compare as common
    ref,a = load(REFERENCE)
    trial,b = load(prefix)
    assert trial['flags']['ANCHOR_BASS']=='1'
    assert {k:v for k,v in trial['flags'].items() if k!='ANCHOR_BASS'}==ref['flags']
    env,bank = common.mapped()
    rows = []
    for old,new in zip(a,b,strict=True):
        row = dict(name=old['name'],group=old['group'],level=old['level'],
                   key=old['cfg']['key'],changed=old!=new,checksFailed=[])
        rows.append(row)
        bad = row['checksFailed']
        if old['group']!='active' and old!=new:
            bad.append('control')
        if 'error' in old or 'error' in new:
            bad.append('declined')
            continue
        fixed,base = hand(old)
        protected,candidate = hand(new)
        bad.extend(k for k,v in fixed.items() if protected[k]!=v)
        n = old['stop']
        bass = old['score'][0][0]
        row.update(before=base,after=candidate,issued=old['wireSHA256']!=new['wireSHA256'],
                   sameGrip=all(g==base['grip'] for g in old['grips'][:n]),
                   lowFifth=base['grip'][0]==bass+7,
                   pivotPitchesChanged=base['pivotPitches']!=candidate['pivotPitches'],
                   pivotFingersChanged=base['pivotFingers']!=candidate['pivotFingers'])
        if row['changed']:
            if not row['issued']:
                bad.append('nonSoundingChange')
            expected = base['grip'][1:]+[bass+19]
            if (not row['sameGrip'] or not row['lowFifth'] or
                new['grips'][:n-1]!=[expected]*(n-1)):
                bad.append('orientation')
            pcs = sorted(old['roles'].values())
            if base['pcs']!=pcs or candidate['pcs']!=pcs:
                bad.append('pitchClasses')
            if base['outside'] or candidate['outside']:
                bad.append('pulseGrip')
        if old['group']=='active' and old['bass']==new['bass']:
            row.update(seconds=old['end']-old['begin'],preSeconds=old['pivot']-old['begin'])
            row['whole'] = common.timings(old,new,env)[12]
            row['pre'] = common.timings(dict(old,end=old['pivot']),dict(new,end=new['pivot']),env)[12]

    def summarize(seq):
        result = dict(cases=len(seq),changed=sum(r['changed'] for r in seq),
                      issuedChange=sum(r.get('issued',False) for r in seq),
                      failures=[r['name'] for r in seq if r['checksFailed']])
        for part in ('before','after'):
            hands = [r[part] for r in seq if part in r]
            result[part] = {k:sum(h[k] for h in hands)
                            for k in ('attacks','pivotAttacks','later','left','carried')}
            result[part]['totalUpper'] = result[part]['attacks']+result[part]['pivotAttacks']
        measured = [r for r in seq if 'whole' in r]
        def totals(items):
            return dict({k:round(sum(x[k] for x in items),6)
                         for k in ('before','after','gain','loss','net')},
                        better=sum(x['net']>0 for x in items),worse=sum(x['net']<0 for x in items))
        if measured:
            result.update(measured=len(measured),sameGrip=sum(r['sameGrip'] for r in measured),
                          lowFifth=sum(r['lowFifth'] for r in measured),
                          pivotPitchesChanged=sum(r['pivotPitchesChanged'] for r in measured),
                          pivotFingersChanged=sum(r['pivotFingersChanged'] for r in measured),
                          seconds=round(sum(r['seconds'] for r in measured),6),
                          preSeconds=round(sum(r['preSeconds'] for r in measured),6))
            for part in ('whole','pre'):
                result[part]={}
                for k in measured[0][part]:
                    values = [r[part][k] for r in measured]
                    result[part][k] = dict(totals(values),
                                           jointGate=totals([x['jointGate'] for x in values]))
        return result

    active = [r for r in rows if r['group']=='active']
    groups = {name:summarize([r for r in rows if r['group']==name])
              for name in ('active','off','sixth','light')}
    groups['changes'] = summarize([r for r in active if r['changed']])
    levels = {level:summarize([r for r in active if r['level']==level])
              for level in (25,50,75,100)}
    output = OUT/('comparison-'+trial['session'][:12]+'.json')
    store(output,dict(reference=ref,trial=trial,bank=bank,db=12,step=common.HOP,
                      window=common.WIDTH,gate=common.GATE,all=summarize(rows),
                      groups=groups,levels=levels,rows=rows))
    print('Issued changes',[(r['name'],r['key']) for r in rows if r.get('issued')])
    print('Failures',[(r['name'],r['checksFailed']) for r in rows if r['checksFailed']])
    for part in ('whole','pre'):
        for k,v in groups['active'][part].items():
            print(part,k,{k:x for k,x in v.items() if k!='jointGate'})
    print('Saved',output)


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action',choices=('issue','compare'))
    cli.add_argument('prefix',nargs='?')
    args = cli.parse_args()
    if args.action=='issue':
        issue(args.prefix)
    else:
        compare(args.prefix)
