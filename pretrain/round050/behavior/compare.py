"""Measure MIDI placements. All numbers are computed from verified schedules."""
import csv,json,sys
from collections import Counter
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from run import PRE,HERE,OUT,BRIDGE,LOCK,pins,sha,fp,filehash
sys.path.insert(0,str(PRE/'round033/recognize'))
from score import observe
from audit import join


def facts(pair,p):
    assert p['status']=='played'
    s=p['structure']
    kind=pair['meter']
    view=observe(p,kind)
    right=view['right']
    feat=view['features']
    prior=p.get('pulse') or {}
    marked=sorted(map(int,p['by_join']))
    joins=[]
    assert len(marked)==(2 if pair['id']>=4 else 0)
    for k in marked:
        j={'degree':('V' if pair['id'] in (4,6) else 'v')}
        d=dict(root=s[k]['degrees']['7'],approaches=marked)
        joins.append(join(j,d,p,k))
    assert len(s)%2==1
    n=len(s)//2
    assert s[n]['t']==12 and s[-1]['t']==24
    holds=lambda k: [r for r in right if r[0]<k<r[1]]
    ornament=sorted([i,m,t,z,k] for i,m,t,z,h,k in p['sites']
                    if h=='R' and k not in ('place','spread','resolution'))
    carried=sum(len(holds(round(v['t']*960))) for v in s[1:])
    complete=sum(j['ok'] for j in joins)
    upper_onsets=sorted((a,m) for a,b,m in right)
    right_original=[r for r in p['rows'] if r['hand']=='R']
    left_original=[r for r in p['rows'] if r['hand']=='L']
    profile=dict(midi=p['midi'],tempo=p['tempo'],registration=p['registration'],
        all_notes=p['notes'],left=view['left'],right=right,first=view['first'],second=view['second'],finish=view['closing'],
        right_body=view['body'],upper_onsets=upper_onsets,bass=[r for r in p['notes'] if r[3]==0],
        attack_times=view['attacks'],lifts=view['lifts'],features=feat,
        schedule=[r[:3] for r in p['notes']],ornament=ornament,
        ornament_sites=sorted(set(r[0] for r in ornament)),
        pitches=sorted(r[2] for r in right),held_at_return=holds(11520),
        positions=[r['voicing'] for r in s],left_assignments=left_original,assignments=p['rows'],
        decisions=[(r.get('action'),r.get('rank'),r.get('keys')) for r in p['lines']],
        marks=joins,heard80=[j['ms80'] for j in joins])
    metrics=dict(strikes=len(right),first=len(view['first']),second=len(view['second']),ornament=len(ornament),
        ornaments_at=len(profile['ornament_sites']),bass_carries=carried,held_into_second=len(holds(11520)),
        due=len(joins),complete=complete,held=sum(bool(j['held']) for j in joins),support80=sum(j['ms80'] for j in joins),
        openings=len(prior.get('opened',[])),triples=len(prior.get('triples',[])),
        compact=len(prior.get('compact',[])),unconfirmed=len(prior.get('unconfirmed',[])),
        **{k:feat[k] for k in ('beat1_entry','beat2_entry','beat1_interior','beat2_interior','equal','dotted','repeated')})
    return profile,metrics


def summary(pairs):
    hits=Counter()
    left=Counter()
    right=Counter()
    labels=pairs[0]['genres']
    changed=[]
    failures=[]
    for pair in pairs:
        a,b=pair['results']
        if any(z['status']!='played' for z in (a,b)):
            failures.append(dict(id=pair['id'],instrument=pair['instrument'],reasons=[z.get('reason',z.get('record')) for z in (a,b)]))
            continue
        x,u=facts(pair,a)
        y,v=facts(pair,b)
        left.update(u)
        right.update(v)
        changes={k:x[k]!=y[k] for k in x}
        changes.update(tempo_only=changes['tempo'] and not changes['all_notes'],
             same_bass_rh_change=not changes['bass'] and changes['right_body'],
             same_left_rh_change=not changes['left'] and changes['right_body'],
             first_only=changes['first'] and not changes['second'],second_only=changes['second'] and not changes['first'],
             both=changes['second'] and changes['first'],judge_failed=(a['judge']!='accepted' or b['judge']!='accepted'),
             different_seed=a['seed']!=b['seed'])
        hits.update(changes)
        if changes['midi'] or changes['assignments'] or changes['judge_failed']:
            changed.append(dict(id=pair['id'],instrument=pair['instrument'],fields=sorted(k for k,v in changes.items() if v)))
    valid=len(pairs)-len(failures)
    for totals in (left,right):
        if valid:totals['repeated']=round(totals['repeated']/valid,4)
    return dict(pairs=len(pairs),complete_pairs=valid,failures=failures,changed=hits,changes=changed,
        aggregate={labels[0]:left,labels[1]:right},
        ideal_body_accuracy=round(.5+.5*hits['right_body']/valid,4) if valid else None)


def main():
    payload=(OUT/'records.json').read_bytes()
    raw=json.loads(payload)
    assert raw['lock']==LOCK==filehash(HERE/'lock.json') and raw['bridge']==sha(BRIDGE)
    assert raw['capture']==filehash(HERE/'run.py') and json.loads((HERE/'lock.json').read_bytes())['pins']==pins()
    pairs=raw['rows']
    assert len(pairs)==128
    wire=json.loads((HERE/'wire.json').read_bytes())
    datum=dict(source=sha(payload),lock=LOCK,driver=raw['capture'],adapter=raw['bridge'],measurement=filehash(Path(__file__)))
    transport=[]
    table=[]
    for i,spec in enumerate(wire):
        b,n,f,d=pairs[4*i:4*i+4]
        assert all(p['id']==spec['id'] and p['meter']==spec['meter'] and p['instrument']==spec['instrument'] for p in (b,n,f,d))
        for p in (b,n,f,d):
            for style,r in zip(p['genres'],p['results'],strict=True):
                if r['status']!='played':
                    table.append([p['id'],p['meter'],p['instrument'],p['route'],style,r['status']])
                    continue
                x,m=facts(p,r)
                table.append([p['id'],p['meter'],p['instrument'],p['route'],style,r['status'],r['seed'],r['style'],
                        r['prior'],(r['pulse'] or {}).get('label',''),r['judge'],r['midi'],fp(r['tempo']),fp(r['rows']),
                        fp(x['left']),fp(x['first']),fp(x['second']),fp(x['finish']),
                        *[m[k] for k in ('first','second','ornament','dotted','equal','repeated','complete','support80')]])
        for k,(source,nominal) in enumerate(zip(b['results'],n['results'],strict=True)):
            info=dict(id=spec['id'],meter=spec['meter'],instrument=spec['instrument'],requested=spec['genres'][k])
            if source['status']==nominal['status']=='played':
                assert source['wire']==spec['fixed'][k]
                info.update(calls=source['calls'],plain_sha=source['midi'],direct_sha=nominal['midi'],
                            direct_style=nominal['style'],direct_prior=nominal['prior'],bridge_style=source['style'],
                            bridge_prior=source['prior'],retries=len(source['calls'])-1,
                            same_midi=source['midi']==nominal['midi'],same_assignment=source['rows']==nominal['rows'],
                            same_clock=source['tempo']==nominal['tempo'],output_hash=fp(source['render']))
            transport.append(info)
    (HERE/'transport.json').write_text(json.dumps(transport,separators=(',',':'))+'\n')
    with (HERE/'cases.csv').open('w',newline='') as h:
        out=csv.writer(h,lineterminator='\n')
        out.writerow('line meter instrument route genre result seed style priority pulse judge midi tempo assignments left first second finish attacks1 attacks2 ornament_notes dotted equal repeated complete support80'.split())
        out.writerows(table)
    datum.update(profiles={},bridge_vs_direct={},measures={})
    for meter in ('3/4','6/8'):
        group=[p for p in wire if p['meter']==meter]
        datum['profiles'][meter]={kind:Counter(','.join(sorted(k for k in a if a[k]!=b[k])) or 'same'
                       for a,b in [p[kind] for p in group]) for kind in ('automatic','bpm','fixed')}
        current=[x for x in transport if x['meter']==meter and 'same_midi' in x]
        datum['bridge_vs_direct'][meter]=dict(tested=len(current),retries=sum(r['retries'] for r in current),
            changed=Counter(r['requested'] for r in current if not r['same_midi']),
            fingers=sum(not r['same_assignment'] for r in current),
            clock=sum(not r['same_clock'] for r in current),
            different_outputs=sum(a['output_hash']!=b['output_hash'] for a,b in zip(current[::2],current[1::2])))
        datum['measures'][meter]={}
        for route in ('bridge','nominal','fixed','pulse'):
            subset=[q for q in pairs if q['meter']==meter and q['route']==route]
            r=datum['measures'][meter][route]=summary(subset)
            print(meter,route,r['complete_pairs'],{k:v for k,v in r['changed'].items() if v})
    print('bridge vs direct',datum['bridge_vs_direct'])
    (HERE/'results.json').write_text(json.dumps(datum,indent=1)+'\n')


if __name__=='__main__':main()
